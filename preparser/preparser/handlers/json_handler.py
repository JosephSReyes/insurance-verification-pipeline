"""JSON file handler with custom JSON-to-Markdown conversion."""

import json
from pathlib import Path
from typing import List

from .base import BaseHandler
from ..models import ProcessedChunk
from ..utils import extract_document_metadata, generate_chunk_id
from ..chunking import SemanticChunker
from ..json_to_markdown import JSONToMarkdownConverter


class JSONHandler(BaseHandler):
    """
    Handler for JSON files with custom JSON-to-Markdown conversion.

    Converts any JSON structure to human-readable Markdown format:
    - Objects → Key-value lists with headers
    - Arrays of objects → Markdown tables
    - Arrays of primitives → Bulleted lists
    - Nested structures → Proper headers and indentation

    Works with any JSON schema - no prior knowledge required.
    """

    SUPPORTED_EXTENSIONS = {'.json'}

    def __init__(self):
        """Initialize the JSON handler with custom converter."""
        super().__init__()
        self._converter = JSONToMarkdownConverter()

    def process(self, file_path: Path) -> str:
        """
        Process JSON file and convert to formatted Markdown.

        Args:
            file_path: Path to JSON file

        Returns:
            Formatted Markdown representation of JSON content

        Raises:
            json.JSONDecodeError: If file is not valid JSON
            Exception: If file processing fails
        """
        self.validate_file(file_path)

        # Load JSON data
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Convert to Markdown using custom converter
        markdown = self._converter.convert(data, title=file_path.stem)
        return markdown

    def process_to_chunks(self, file_path: Path) -> List[ProcessedChunk]:
        """
        Process JSON file and intelligently chunk by semantic boundaries.

        Uses custom converter to transform JSON to formatted Markdown, then
        applies intelligent chunking to split large files at natural boundaries.

        Args:
            file_path: Path to JSON file

        Returns:
            List of ProcessedChunk objects

        Raises:
            json.JSONDecodeError: If file is not valid JSON
            Exception: If file processing fails
        """
        self.validate_file(file_path)

        # Convert JSON to formatted Markdown
        text = self.process(file_path)

        # Extract document metadata
        doc_metadata = extract_document_metadata(file_path)

        # Use semantic chunker
        chunker = SemanticChunker(
            max_chunk_size=5000,  # Soft limit
            min_chunk_size=100,
            respect_boundaries=True
        )

        text_chunks = chunker.chunk_text(text)

        # Convert to ProcessedChunk objects
        chunks = []
        for idx, text_chunk in enumerate(text_chunks):
            chunk = ProcessedChunk(
                document_id=doc_metadata["document_id"],
                source_identifier=doc_metadata["source_identifier"],
                chunk_id=generate_chunk_id(doc_metadata["document_id"], chunk_index=idx),
                text=text_chunk.text,
                section_title=text_chunk.section_title,
                content_type="structured_data",
                file_type=doc_metadata.get("file_type"),
                timestamp=doc_metadata.get("timestamp"),
                tags=["json", "structured"],
                metadata={
                    "full_path": str(file_path),
                    "chunk_index": idx,
                    "total_chunks": len(text_chunks)
                }
            )
            chunks.append(chunk)

        return chunks

