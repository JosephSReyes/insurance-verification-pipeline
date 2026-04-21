"""Output writers for processed files."""

import json
from pathlib import Path
from typing import Optional, Union

from .models import ProcessedFile, ProcessedChunk


class OutputWriter:
    """
    Writer for processed file outputs.

    Supports:
    - JSONL format (one JSON object per line)
    - Individual text files (optional, for debugging)
    - Markdown files (individual .md files per input file)
    """

    def __init__(
        self,
        output_dir: Path,
        write_jsonl: bool = True,
        write_txt: bool = False,
        write_markdown: bool = False,
        jsonl_filename: str = "results.jsonl"
    ):
        """
        Initialize output writer.

        Args:
            output_dir: Directory for output files
            write_jsonl: Whether to write JSONL file (default: True)
            write_txt: Whether to write individual .txt files (default: False)
            write_markdown: Whether to write individual .md files (default: False)
            jsonl_filename: Name of JSONL output file (default: "results.jsonl")
        """
        # Normalize output_dir to Path
        self.output_dir = Path(output_dir) if isinstance(output_dir, str) else output_dir
        self.write_jsonl = write_jsonl
        self.write_txt = write_txt
        self.write_markdown = write_markdown
        self.jsonl_filename = jsonl_filename

        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # JSONL file path
        self.jsonl_path = self.output_dir / jsonl_filename

        # Text files subdirectory
        if self.write_txt:
            self.txt_dir = self.output_dir / "txt_files"
            self.txt_dir.mkdir(parents=True, exist_ok=True)

        # Markdown files subdirectory
        if self.write_markdown:
            self.md_dir = self.output_dir / "markdown"
            self.md_dir.mkdir(parents=True, exist_ok=True)

        # Initialize JSONL file (truncate if exists)
        if self.write_jsonl:
            self.jsonl_path.write_text('', encoding='utf-8')

    def write(self, processed_item: Union[ProcessedFile, ProcessedChunk]) -> None:
        """
        Write a processed file or chunk to output.

        Args:
            processed_item: ProcessedFile or ProcessedChunk object to write
        """
        if self.write_jsonl:
            self._write_jsonl(processed_item)

        if self.write_txt:
            self._write_txt(processed_item)

        if self.write_markdown:
            self._write_markdown(processed_item)

    def write_markdown_from_docling(self, markdown_content: str, source_file_path: Path) -> None:
        """
        Write Markdown content directly from Docling conversion.

        Args:
            markdown_content: Markdown content from Docling
            source_file_path: Original source file path (used for naming)
        """
        if not self.write_markdown:
            return

        # Create safe filename based on source file with original extension
        safe_filename = self._safe_filename(source_file_path.stem)
        original_ext = source_file_path.suffix.lstrip('.').lower()  # Remove dot and lowercase
        md_path = self.md_dir / f"{safe_filename}_{original_ext}.md"

        # Write markdown content
        md_path.write_text(markdown_content, encoding='utf-8')

    def _write_jsonl(self, processed_item: Union[ProcessedFile, ProcessedChunk]) -> None:
        """
        Append processed file or chunk to JSONL file.

        Args:
            processed_item: ProcessedFile or ProcessedChunk object
        """
        with open(self.jsonl_path, 'a', encoding='utf-8') as f:
            json_str = processed_item.to_json()
            f.write(json_str + '\n')

    def _write_txt(self, processed_item: Union[ProcessedFile, ProcessedChunk]) -> None:
        """
        Write processed file or chunk as individual text file.

        Args:
            processed_item: ProcessedFile or ProcessedChunk object
        """
        # Determine filename based on type
        if isinstance(processed_item, ProcessedChunk):
            base_name = f"{processed_item.chunk_id}"
        else:
            base_name = processed_item.filename

        # Create safe filename (replace unsafe characters)
        safe_filename = self._safe_filename(base_name)
        txt_path = self.txt_dir / f"{safe_filename}.txt"

        # Write text content
        txt_path.write_text(processed_item.text, encoding='utf-8')

    def _write_markdown(self, processed_item: Union[ProcessedFile, ProcessedChunk]) -> None:
        """
        Write processed file or chunk as individual markdown file.

        Args:
            processed_item: ProcessedFile or ProcessedChunk object
        """
        # Determine filename based on type
        if isinstance(processed_item, ProcessedChunk):
            base_name = f"{processed_item.chunk_id}"
        else:
            base_name = processed_item.filename

        # Create safe filename (replace unsafe characters)
        safe_filename = self._safe_filename(base_name)
        md_path = self.md_dir / f"{safe_filename}.md"

        # Write markdown content
        md_path.write_text(processed_item.text, encoding='utf-8')

    def _safe_filename(self, filename: str) -> str:
        """
        Convert filename to safe filesystem name.

        Args:
            filename: Original filename

        Returns:
            Safe filename (removes/replaces unsafe characters)
        """
        # Remove path separators and other unsafe characters
        unsafe_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        safe_name = filename

        for char in unsafe_chars:
            safe_name = safe_name.replace(char, '_')

        return safe_name

    def get_jsonl_path(self) -> Optional[Path]:
        """
        Get path to JSONL output file.

        Returns:
            Path to JSONL file if enabled, None otherwise
        """
        return self.jsonl_path if self.write_jsonl else None
