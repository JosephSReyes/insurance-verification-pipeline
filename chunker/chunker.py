"""
Chunker - semantically chunks simplified field-value text into logical groups.
"""
import logging
from typing import Iterator, Dict, Any
from utils import parse_line


logger = logging.getLogger('chunker')


class Chunker:
    """
    Chunks simplified field-value entries into semantic groups.

    Detects natural entity boundaries based on repeating high-level keys
    and groups related fields together.
    """

    # High-level keys that indicate the start of a new entity
    ENTITY_BOUNDARY_KEYS = {
        'patient_subscriber_id',      # New patient record
        'categories_name',             # New benefit category
        'insurance_reference_id',      # New insurance reference
        'title',                       # Meta information section
        'claims_address',              # Claims/benefits section
        'code',                        # Procedure history section
    }

    # Keys that indicate chunk type
    CHUNK_TYPE_INDICATORS = {
        'patient_subscriber_id': 'patient_policy',
        'categories_name': 'benefit_category',
        'insurance_reference_id': 'plan_details',
        'title': 'meta_information',
        'claims_address': 'claims_benefits',
        'code': 'procedure_history',
    }

    def __init__(self, max_chunk_size: int = 500):
        """
        Initialize the chunker.

        Args:
            max_chunk_size: Maximum number of lines per chunk (safety limit)
        """
        self.max_chunk_size = max_chunk_size
        self.chunk_counter = 0

    def detect_chunk_boundary(self, field: str, current_chunk: list[str]) -> bool:
        """
        Detect if we should start a new chunk.

        Args:
            field: The field name from current line
            current_chunk: Current accumulated chunk lines

        Returns:
            True if we should start a new chunk
        """
        # Don't create boundary on first line
        if not current_chunk:
            return False

        # Check if this is a repeating entity boundary key
        if field in self.ENTITY_BOUNDARY_KEYS:
            # Check if we've seen this key before in the current chunk
            for line in current_chunk:
                parsed = parse_line(line)
                if parsed and parsed[0] == field:
                    # This is a repeat of the same entity key
                    logger.debug(f"Boundary detected: repeating key '{field}'")
                    return True

            # Special handling for certain transitions
            # If current chunk has categories_ fields and we see a new categories_name
            if field == 'categories_name' and any('categories_' in line for line in current_chunk):
                logger.debug(f"Boundary detected: new category starting")
                return True

            # If current chunk has patient fields and we see a new patient_subscriber_id
            if field == 'patient_subscriber_id' and any('patient_' in line for line in current_chunk):
                logger.debug(f"Boundary detected: new patient starting")
                return True

        # Safety: enforce max chunk size
        if len(current_chunk) >= self.max_chunk_size:
            logger.warning(f"Chunk size limit reached ({self.max_chunk_size}), forcing boundary")
            return True

        return False

    def determine_chunk_type(self, lines: list[str]) -> str:
        """
        Determine the type of chunk based on its content.

        Args:
            lines: List of lines in the chunk

        Returns:
            Chunk type identifier
        """
        # Check for type indicators in order of priority
        for line in lines:
            parsed = parse_line(line)
            if not parsed:
                continue

            field, _ = parsed
            if field in self.CHUNK_TYPE_INDICATORS:
                return self.CHUNK_TYPE_INDICATORS[field]

        # Default to generic type
        return 'unknown'

    def extract_entity_id(self, lines: list[str], chunk_type: str) -> str:
        """
        Extract a meaningful entity ID from the chunk.

        Args:
            lines: List of lines in the chunk
            chunk_type: Type of the chunk

        Returns:
            Entity ID string
        """
        field_map = {}
        for line in lines:
            parsed = parse_line(line)
            if parsed:
                field, value = parsed
                field_map[field] = value

        # Build entity ID based on chunk type
        if chunk_type == 'patient_policy':
            subscriber_id = field_map.get('patient_subscriber_id', 'unknown')
            first_name = field_map.get('patient_first_name', '')
            last_name = field_map.get('patient_last_name', '')
            name = f"{first_name}_{last_name}".strip('_')
            return f"patient_{subscriber_id}_{name}" if name else f"patient_{subscriber_id}"

        elif chunk_type == 'benefit_category':
            cat_name = field_map.get('categories_name', 'unknown')
            cat_id = field_map.get('categories_id', '')
            return f"category_{cat_id}_{cat_name.replace(' ', '_')}" if cat_id else f"category_{cat_name.replace(' ', '_')}"

        elif chunk_type == 'plan_details':
            ref_id = field_map.get('insurance_reference_id', 'unknown')
            return f"plan_{ref_id[:16]}"  # Truncate long IDs

        elif chunk_type == 'procedure_history':
            code = field_map.get('code', 'unknown')
            return f"procedure_{code}"

        else:
            return f"{chunk_type}_unknown"

    def create_chunk(self, lines: list[str], start_line: int) -> Dict[str, Any]:
        """
        Create a chunk object from accumulated lines.

        Args:
            lines: List of lines in the chunk
            start_line: Starting line number (1-indexed)

        Returns:
            Chunk dictionary
        """
        self.chunk_counter += 1
        chunk_type = self.determine_chunk_type(lines)
        entity_id = self.extract_entity_id(lines, chunk_type)

        return {
            'chunk_id': self.chunk_counter,
            'chunk_type': chunk_type,
            'entity_id': entity_id,
            'line_count': len(lines),
            'start_line': start_line,
            'end_line': start_line + len(lines) - 1,
            'lines': lines
        }

    def chunk_lines(self, lines: Iterator[str]) -> Iterator[Dict[str, Any]]:
        """
        Chunk lines into semantic groups.

        Args:
            lines: Iterator of text lines in 'field: value' format

        Yields:
            Chunk dictionaries
        """
        current_chunk = []
        start_line = 1
        line_number = 0

        for line in lines:
            line_number += 1
            parsed = parse_line(line)

            if not parsed:
                logger.warning(f"Skipping malformed line {line_number}: {line[:50]}...")
                continue

            field, value = parsed

            # Check if we should start a new chunk
            if self.detect_chunk_boundary(field, current_chunk):
                # Yield current chunk
                if current_chunk:
                    yield self.create_chunk(current_chunk, start_line)

                # Start new chunk
                current_chunk = [line]
                start_line = line_number
            else:
                # Add to current chunk
                current_chunk.append(line)

        # Yield final chunk
        if current_chunk:
            yield self.create_chunk(current_chunk, start_line)

        logger.info(f"Created {self.chunk_counter} chunks from {line_number} lines")
