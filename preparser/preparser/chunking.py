"""Intelligent semantic chunking for structured text data."""

import re
from typing import List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class TextChunk:
    """Represents a semantically coherent chunk of text."""
    text: str
    section_title: Optional[str] = None
    start_line: int = 0
    end_line: int = 0


class SemanticChunker:
    """
    Intelligently chunks structured text based on semantic boundaries.

    Works generically across different data structures by detecting:
    - Array index changes: [0] → [1]
    - Top-level key changes: subscriberId → categories[0]
    - Nesting depth changes
    - Section markers and blank lines

    Does NOT assume specific field names or data structures.
    """

    def __init__(
        self,
        max_chunk_size: int = 5000,
        min_chunk_size: int = 100,
        respect_boundaries: bool = True
    ):
        """
        Initialize semantic chunker.

        Args:
            max_chunk_size: Maximum characters per chunk (soft limit)
            min_chunk_size: Minimum characters per chunk
            respect_boundaries: If True, never split across semantic boundaries
        """
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.respect_boundaries = respect_boundaries

    def chunk_text(self, text: str) -> List[TextChunk]:
        """
        Chunk text based on semantic boundaries.

        Args:
            text: Input text to chunk

        Returns:
            List of TextChunk objects
        """
        if not text or not text.strip():
            return []

        lines = text.split('\n')

        # Detect boundaries
        boundaries = self._detect_boundaries(lines)

        # Create chunks from boundaries
        chunks = self._create_chunks_from_boundaries(lines, boundaries)

        return chunks

    def _detect_boundaries(self, lines: List[str]) -> List[int]:
        """
        Detect semantic boundaries in the text.

        Returns list of line indices where boundaries occur.
        """
        boundaries = [0]  # Always start with first line

        for i in range(1, len(lines)):
            if self._is_boundary(lines[i-1], lines[i], i):
                boundaries.append(i)

        return boundaries

    def _is_boundary(self, prev_line: str, current_line: str, line_num: int) -> bool:
        """
        Determine if there's a semantic boundary between two lines.

        Detects:
        - Array index changes: [0].field → [1].field
        - Top-level key changes: field → categories[0].field
        - Nesting depth changes
        - Blank line separators
        - Section headers (lines with ## or all caps)
        """
        # Blank lines are boundaries
        if not prev_line.strip() or not current_line.strip():
            return not current_line.strip()  # Only if current is blank

        # Extract structured patterns
        prev_pattern = self._extract_pattern(prev_line)
        curr_pattern = self._extract_pattern(current_line)

        # No pattern detected - check for headers
        if not prev_pattern or not curr_pattern:
            # Check if current line looks like a header
            if self._is_header(current_line):
                return True
            return False

        # Array index change: [0] → [1]
        if prev_pattern['array_index'] != curr_pattern['array_index']:
            # Only if root path is same
            if prev_pattern['root_key'] == curr_pattern['root_key']:
                return True

        # Top-level key change: subscriberId → categories[0]
        if prev_pattern['root_key'] != curr_pattern['root_key']:
            return True

        # Significant nesting depth change (2+ levels)
        if abs(prev_pattern['depth'] - curr_pattern['depth']) >= 2:
            return True

        return False

    def _extract_pattern(self, line: str) -> Optional[dict]:
        """
        Extract structural pattern from a line.

        Examples:
        - "[0].subscriberId: 100234567" → {root_key: '', array_index: 0, depth: 1}
        - "categories[0].name: Oral Exams" → {root_key: 'categories', array_index: 0, depth: 2}
        - "subscriberId: 100234567" → {root_key: 'subscriberId', array_index: None, depth: 0}
        """
        # Pattern: [index].path or key.path or just text

        # Check for array pattern: [0].field or categories[0].field
        array_match = re.match(r'^(\w*)\[(\d+)\]\.', line)
        if array_match:
            root_key = array_match.group(1) or ''
            array_index = int(array_match.group(2))
            depth = line.count('.')
            return {
                'root_key': root_key,
                'array_index': array_index,
                'depth': depth,
                'full_path': line.split(':')[0].strip() if ':' in line else line.strip()
            }

        # Check for key-value pattern: key: value
        kv_match = re.match(r'^(\w+(?:\[\d+\])?(?:\.\w+(?:\[\d+\])?)*)\s*:', line)
        if kv_match:
            path = kv_match.group(1)
            root_key = path.split('.')[0].split('[')[0]
            depth = path.count('.')
            return {
                'root_key': root_key,
                'array_index': None,
                'depth': depth,
                'full_path': path
            }

        return None

    def _is_header(self, line: str) -> bool:
        """Check if line looks like a section header."""
        stripped = line.strip()

        # Markdown headers
        if stripped.startswith('#'):
            return True

        # All caps with reasonable length (likely a header)
        if stripped.isupper() and 3 <= len(stripped) <= 50:
            return True

        # Lines ending with colon (section markers)
        if stripped.endswith(':') and len(stripped.split()) <= 5:
            return True

        # Lines with --- separator
        if stripped.startswith('---'):
            return True

        return False

    def _create_chunks_from_boundaries(
        self,
        lines: List[str],
        boundaries: List[int]
    ) -> List[TextChunk]:
        """
        Create chunks from detected boundaries.

        Respects max_chunk_size while trying to maintain semantic coherence.
        """
        chunks = []

        for i in range(len(boundaries)):
            start_idx = boundaries[i]
            end_idx = boundaries[i + 1] if i + 1 < len(boundaries) else len(lines)

            # Get section lines
            section_lines = lines[start_idx:end_idx]
            section_text = '\n'.join(section_lines)

            # Extract section title
            section_title = self._extract_section_title(section_lines)

            # If section is too large, split it further (while respecting boundaries if possible)
            if len(section_text) > self.max_chunk_size:
                # Try to split at sub-boundaries
                sub_chunks = self._split_large_section(section_lines, start_idx)
                chunks.extend(sub_chunks)
            else:
                # Create single chunk
                chunk = TextChunk(
                    text=section_text.strip(),
                    section_title=section_title,
                    start_line=start_idx,
                    end_line=end_idx
                )
                chunks.append(chunk)

        # Merge tiny chunks with neighbors
        chunks = self._merge_small_chunks(chunks)

        return chunks

    def _extract_section_title(self, lines: List[str]) -> Optional[str]:
        """Extract a title from the first few lines of a section."""
        for line in lines[:3]:  # Check first 3 lines
            stripped = line.strip()

            # Markdown header
            if stripped.startswith('#'):
                return stripped.lstrip('#').strip()

            # All caps header
            if stripped.isupper() and 3 <= len(stripped) <= 50:
                return stripped

            # First key in structured data
            if ':' in stripped:
                key = stripped.split(':')[0].strip()
                # For patterns like [0].name or categories[0].name
                if '.' in key:
                    parts = key.split('.')
                    return parts[-1]  # Return the last part (e.g., 'name')
                return key

        return None

    def _split_large_section(
        self,
        lines: List[str],
        start_line_num: int
    ) -> List[TextChunk]:
        """Split a large section into smaller chunks at natural boundaries."""
        chunks = []
        current_chunk = []
        current_size = 0
        chunk_start = start_line_num

        for i, line in enumerate(lines):
            line_size = len(line) + 1  # +1 for newline

            # Check if adding this line would exceed max size
            if current_size + line_size > self.max_chunk_size and current_chunk:
                # Create chunk from accumulated lines
                chunk_text = '\n'.join(current_chunk).strip()
                if chunk_text:
                    chunks.append(TextChunk(
                        text=chunk_text,
                        section_title=self._extract_section_title(current_chunk),
                        start_line=chunk_start,
                        end_line=chunk_start + len(current_chunk)
                    ))

                # Start new chunk
                current_chunk = [line]
                current_size = line_size
                chunk_start = start_line_num + i
            else:
                current_chunk.append(line)
                current_size += line_size

        # Add remaining lines
        if current_chunk:
            chunk_text = '\n'.join(current_chunk).strip()
            if chunk_text:
                chunks.append(TextChunk(
                    text=chunk_text,
                    section_title=self._extract_section_title(current_chunk),
                    start_line=chunk_start,
                    end_line=chunk_start + len(current_chunk)
                ))

        return chunks

    def _merge_small_chunks(self, chunks: List[TextChunk]) -> List[TextChunk]:
        """Merge chunks that are too small with their neighbors."""
        if not chunks:
            return chunks

        merged = []
        i = 0

        while i < len(chunks):
            current = chunks[i]

            # If chunk is too small and there's a next chunk, merge them
            if len(current.text) < self.min_chunk_size and i + 1 < len(chunks):
                next_chunk = chunks[i + 1]
                merged_text = current.text + '\n\n' + next_chunk.text
                merged_chunk = TextChunk(
                    text=merged_text,
                    section_title=current.section_title or next_chunk.section_title,
                    start_line=current.start_line,
                    end_line=next_chunk.end_line
                )
                merged.append(merged_chunk)
                i += 2  # Skip next chunk since we merged it
            else:
                merged.append(current)
                i += 1

        return merged
