"""
MarkdownChunker - semantically chunks markdown documents for insurance verification RAG.

Designed for chunking insurance documents (EOBs, policies, benefit summaries) into
semantic units appropriate for retrieval-augmented generation (RAG).
"""
import logging
import re
import hashlib
from pathlib import Path
from typing import List, Dict, Any


logger = logging.getLogger('chunker')


class MarkdownChunker:
    """
    Chunks markdown documents with strategies optimized for insurance documents.

    Key features:
    - Preserves markdown structure (headers, tables, lists)
    - Splits on semantic boundaries (sections, benefit categories)
    - Maintains context with overlap
    - Handles tables and structured data appropriately
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the markdown chunker.

        Args:
            chunk_size: Target chunk size in characters (not strict limit)
            chunk_overlap: Overlap between chunks in characters for context preservation
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.chunk_counter = 0

    def chunk_markdown_directory(self, markdown_dir: Path, patient_name: str) -> List[Dict[str, Any]]:
        """
        Process all markdown files in a directory and create semantic chunks.

        Args:
            markdown_dir: Path to directory containing markdown files
            patient_name: Patient folder name for metadata

        Returns:
            List of chunk dictionaries compatible with Embedder
        """
        all_chunks = []
        md_files = sorted(markdown_dir.glob('*.md'))

        logger.info(f"Found {len(md_files)} markdown files to chunk")

        for md_file in md_files:
            try:
                content = md_file.read_text(encoding='utf-8')

                # Create chunks from this document
                doc_chunks = self.chunk_markdown_content(
                    content=content,
                    source_file=md_file.name,
                    document_id=md_file.stem,
                    patient_name=patient_name
                )

                all_chunks.extend(doc_chunks)
                logger.debug(f"Chunked {md_file.name}: {len(doc_chunks)} chunks")

            except Exception as e:
                logger.warning(f"Failed to chunk {md_file.name}: {e}")
                continue

        logger.info(f"Created {len(all_chunks)} total chunks from {len(md_files)} files")
        return all_chunks

    def chunk_markdown_content(self, content: str, source_file: str,
                               document_id: str, patient_name: str) -> List[Dict[str, Any]]:
        """
        Chunk a single markdown document into semantic units.

        Strategy:
        1. Split on headers (## and ###) first for major sections
        2. For large sections, split on paragraph boundaries
        3. Preserve tables as complete units
        4. Add overlap for context preservation

        Args:
            content: Markdown content to chunk
            source_file: Source filename for metadata
            document_id: Document identifier
            patient_name: Patient name for metadata

        Returns:
            List of chunk dictionaries
        """
        chunks = []

        # First, try to split on headers (section-based chunking)
        sections = self._split_by_headers(content)

        for section_idx, section in enumerate(sections):
            section_header = section.get('header', '')
            section_content = section.get('content', '')
            section_level = section.get('level', 0)

            # If section is small enough, keep it as one chunk
            if len(section_content) <= self.chunk_size * 1.5:
                chunk = self._create_chunk(
                    text=section_content,
                    source_file=source_file,
                    document_id=document_id,
                    patient_name=patient_name,
                    section_title=section_header,
                    chunk_index=len(chunks)
                )
                chunks.append(chunk)
            else:
                # Section is too large, split further
                sub_chunks = self._split_large_section(
                    content=section_content,
                    section_header=section_header
                )

                for sub_chunk_text in sub_chunks:
                    chunk = self._create_chunk(
                        text=sub_chunk_text,
                        source_file=source_file,
                        document_id=document_id,
                        patient_name=patient_name,
                        section_title=section_header,
                        chunk_index=len(chunks)
                    )
                    chunks.append(chunk)

        return chunks

    def _split_by_headers(self, content: str) -> List[Dict[str, Any]]:
        """
        Split markdown content by headers (##, ###, etc).

        Returns:
            List of sections with header and content
        """
        sections = []

        # Match headers: ## Title or ### Title
        header_pattern = r'^(#{2,6})\s+(.+)$'
        lines = content.split('\n')

        current_section = {'header': '', 'content': '', 'level': 0}

        for line in lines:
            header_match = re.match(header_pattern, line)

            if header_match:
                # Save previous section if it has content
                if current_section['content'].strip():
                    sections.append(current_section)

                # Start new section
                level = len(header_match.group(1))
                header_text = header_match.group(2).strip()
                current_section = {
                    'header': header_text,
                    'content': line + '\n',  # Include header in content
                    'level': level
                }
            else:
                current_section['content'] += line + '\n'

        # Add final section
        if current_section['content'].strip():
            sections.append(current_section)

        # If no sections found, treat entire content as one section
        if not sections:
            sections.append({
                'header': 'Document Content',
                'content': content,
                'level': 0
            })

        return sections

    def _split_large_section(self, content: str, section_header: str) -> List[str]:
        """
        Split a large section into smaller chunks while preserving context.

        Args:
            content: Section content to split
            section_header: Section header for context

        Returns:
            List of chunk texts
        """
        chunks = []

        # Split on double newlines (paragraphs) first
        paragraphs = content.split('\n\n')

        current_chunk = section_header + '\n\n' if section_header else ''

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # Check if adding this paragraph would exceed chunk size
            potential_chunk = current_chunk + para + '\n\n'

            if len(potential_chunk) > self.chunk_size and current_chunk:
                # Save current chunk
                chunks.append(current_chunk.strip())

                # Start new chunk with overlap (last paragraph + header)
                overlap_text = self._get_overlap_text(current_chunk)
                current_chunk = overlap_text + para + '\n\n'
            else:
                current_chunk = potential_chunk

        # Add remaining content
        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks if chunks else [content]

    def _get_overlap_text(self, text: str) -> str:
        """
        Extract overlap text from end of previous chunk.

        Args:
            text: Previous chunk text

        Returns:
            Overlap text for next chunk
        """
        if len(text) <= self.chunk_overlap:
            return text

        # Try to find a good break point (end of sentence or paragraph)
        overlap_start = len(text) - self.chunk_overlap
        text_segment = text[overlap_start:]

        # Look for paragraph break
        para_break = text_segment.find('\n\n')
        if para_break > 0:
            return text_segment[para_break:].strip() + '\n\n'

        # Look for sentence break
        sentence_break = re.search(r'[.!?]\s+', text_segment)
        if sentence_break:
            return text_segment[sentence_break.end():].strip() + '\n\n'

        # Just use character overlap
        return text_segment + '\n\n'

    def _create_chunk(self, text: str, source_file: str, document_id: str,
                     patient_name: str, section_title: str, chunk_index: int) -> Dict[str, Any]:
        """
        Create a chunk dictionary compatible with Embedder.

        Args:
            text: Chunk text content
            source_file: Source filename
            document_id: Document identifier
            patient_name: Patient name
            section_title: Section/header title
            chunk_index: Index of this chunk

        Returns:
            Chunk dictionary
        """
        # Generate unique chunk ID
        chunk_id = self._generate_chunk_id(document_id, chunk_index, text)

        # Determine content type from file name
        content_type = self._infer_content_type(source_file, text)

        return {
            'chunk_id': chunk_id,
            'text': text,
            'document_id': document_id,
            'source_identifier': source_file,
            'file_type': 'markdown',
            'content_type': content_type,
            'section_title': section_title or 'Unknown',
            'metadata': {
                'original_filename': source_file,
                'chunk_index': chunk_index,
                'patient_name': patient_name,
                'chunk_size': len(text),
            }
        }

    def _generate_chunk_id(self, document_id: str, chunk_index: int, text: str) -> str:
        """
        Generate a unique, stable chunk ID.

        Args:
            document_id: Document identifier
            chunk_index: Chunk index
            text: Chunk text for hash

        Returns:
            Unique chunk ID
        """
        # Use first 8 chars of content hash for uniqueness
        content_hash = hashlib.md5(text.encode('utf-8')).hexdigest()[:8]
        return f"{document_id}_chunk_{chunk_index}_{content_hash}"

    def _infer_content_type(self, filename: str, text: str) -> str:
        """
        Infer content type from filename and text content.

        Args:
            filename: Source filename
            text: Text content

        Returns:
            Content type string
        """
        filename_lower = filename.lower()

        # Check filename patterns
        if 'benefit' in filename_lower:
            return 'benefits'
        elif 'coverage' in filename_lower:
            return 'coverage'
        elif 'policy' in filename_lower or 'plan' in filename_lower:
            return 'policy'
        elif 'claim' in filename_lower:
            return 'claims'
        elif 'patient' in filename_lower or 'member' in filename_lower:
            return 'patient_info'
        elif 'procedure' in filename_lower or 'treatment' in filename_lower:
            return 'treatment'
        elif 'eob' in filename_lower or 'explanation' in filename_lower:
            return 'eob'

        # Check content patterns
        text_lower = text.lower()
        if 'deductible' in text_lower or 'coinsurance' in text_lower:
            return 'benefits'
        elif 'claim' in text_lower:
            return 'claims'
        elif 'coverage' in text_lower:
            return 'coverage'

        return 'document'
