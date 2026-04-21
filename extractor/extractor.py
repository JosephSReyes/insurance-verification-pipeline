"""
Core extraction logic for converting PreParser output to semantic meaning chunks.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Iterator

from parsers import HybridParser
from field_mapper import FieldMapper
from utils import read_jsonl, write_jsonl


logger = logging.getLogger('extractor')


class MeaningChunk:
    """Represents a single semantic meaning chunk."""

    def __init__(self, field: str, value: str, source_file: str,
                 source_line: int, confidence: float):
        self.field = field
        self.value = value
        self.source_file = source_file
        self.source_line = source_line
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSONL output."""
        return {
            'field': self.field,
            'value': self.value,
            'source_file': self.source_file,
            'source_line': self.source_line,
            'confidence': self.confidence,
        }


class Extractor:
    """
    Main extractor class that processes PreParser output into semantic chunks.
    """

    def __init__(self, output_base_dir: Path):
        """
        Initialize the extractor.

        Args:
            output_base_dir: Base directory for output files
        """
        self.output_base_dir = Path(output_base_dir)
        self.parser = HybridParser()
        self.field_mapper = FieldMapper()

    def process_patient_folder(self, patient_folder: Path) -> int:
        """
        Process a single patient folder.

        Args:
            patient_folder: Path to patient folder containing results.jsonl

        Returns:
            Number of meaning chunks extracted
        """
        patient_name = patient_folder.name
        results_file = patient_folder / 'results.jsonl'

        if not results_file.exists():
            logger.error(f"Results file not found: {results_file}")
            return 0

        logger.info(f"Processing patient: {patient_name}")

        # Extract meaning chunks
        chunks = list(self._extract_chunks(results_file))

        if not chunks:
            logger.warning(f"No chunks extracted for {patient_name}")
            return 0

        # Write output
        output_dir = self.output_base_dir / patient_name
        output_file = output_dir / 'extractor_results.jsonl'

        chunk_dicts = (chunk.to_dict() for chunk in chunks)
        count = write_jsonl(output_file, chunk_dicts)

        logger.info(f"Extracted {count} meaning chunks for {patient_name} -> {output_file}")

        return count

    def _extract_chunks(self, results_file: Path) -> Iterator[MeaningChunk]:
        """
        Extract meaning chunks from a results.jsonl file.

        Args:
            results_file: Path to results.jsonl file

        Yields:
            MeaningChunk objects
        """
        for line_num, record in enumerate(read_jsonl(results_file), 1):
            # Get source file info
            source_filename = record.get('filename', 'unknown')
            text = record.get('text', '')

            if not text:
                logger.debug(f"Skipping empty text in {source_filename}")
                continue

            # Parse the text to extract fields
            fields, confidence = self.parser.parse(text)

            # Convert each field to a meaning chunk
            for raw_key, value in fields.items():
                # Map raw key to semantic field name
                semantic_field = self.field_mapper.map_field_name(raw_key)

                yield MeaningChunk(
                    field=semantic_field,
                    value=value,
                    source_file=source_filename,
                    source_line=line_num,
                    confidence=confidence,
                )

    def process_batch(self, patient_folders: list[Path]) -> Dict[str, int]:
        """
        Process multiple patient folders in batch.

        Args:
            patient_folders: List of patient folder paths

        Returns:
            Dictionary mapping patient names to chunk counts
        """
        results = {}

        for folder in patient_folders:
            patient_name = folder.name
            try:
                count = self.process_patient_folder(folder)
                results[patient_name] = count
            except Exception as e:
                logger.error(f"Error processing {patient_name}: {e}")
                results[patient_name] = 0

        return results
