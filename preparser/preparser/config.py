"""Configuration management for PreParser."""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParallelConfig:
    """
    Configuration for parallel processing.

    Attributes:
        enabled: Whether to use parallel processing
        num_workers: Number of worker processes (None = cpu_count() - 1)
        use_processes: If True, use ProcessPoolExecutor; if False, use ThreadPoolExecutor
    """
    enabled: bool = False
    num_workers: Optional[int] = None
    use_processes: bool = True

    def get_num_workers(self) -> int:
        """
        Get the number of workers to use.

        Returns:
            Number of workers (defaults to cpu_count() - 1)
        """
        if self.num_workers is not None:
            return max(1, self.num_workers)

        # Default: cpu_count() - 1, minimum 1
        cpu_count = os.cpu_count() or 1
        return max(1, cpu_count - 1)


@dataclass
class CleanupConfig:
    """
    Configuration for text cleanup.

    Attributes:
        enabled: Whether to apply text cleanup
        remove_null_bytes: Remove null bytes (\x00)
        remove_control_chars: Remove non-printable control characters
        normalize_whitespace: Normalize excessive whitespace
        normalize_line_breaks: Normalize different line break styles
    """
    enabled: bool = True
    remove_null_bytes: bool = True
    remove_control_chars: bool = True
    normalize_whitespace: bool = True
    normalize_line_breaks: bool = True


@dataclass
class PDFOCRConfig:
    """
    Configuration for PDF+OCR hybrid processing.

    Attributes:
        extract_images: Whether to extract and OCR embedded images
        ocr_language: Tesseract language code for OCR
        min_image_size: Minimum image size (width * height) to process
        log_image_failures: Whether to log individual image OCR failures
    """
    extract_images: bool = True
    ocr_language: str = 'eng'
    min_image_size: int = 100  # pixels (e.g., 10x10)
    log_image_failures: bool = True


@dataclass
class ExcelConfig:
    """
    Configuration for Excel file processing.

    Attributes:
        extract_all_sheets: Whether to extract all sheets or just first sheet
        include_sheet_headers: Whether to include sheet name headers
        empty_cell_marker: Text to use for empty cells
    """
    extract_all_sheets: bool = True
    include_sheet_headers: bool = True
    empty_cell_marker: str = "<empty>"


@dataclass
class PreParserConfig:
    """
    Main configuration object for PreParser.

    This provides a clean, composable way to configure all PreParser features
    without parameter explosion in the main API.

    Example:
        >>> config = PreParserConfig(
        ...     parallel=ParallelConfig(enabled=True, num_workers=4),
        ...     cleanup=CleanupConfig(enabled=True),
        ...     pdf_ocr=PDFOCRConfig(extract_images=True)
        ... )
        >>> result = process_folder(input_dir="...", output_dir="...", config=config)
    """
    # Sub-configurations
    parallel: ParallelConfig = field(default_factory=ParallelConfig)
    cleanup: CleanupConfig = field(default_factory=CleanupConfig)
    pdf_ocr: PDFOCRConfig = field(default_factory=PDFOCRConfig)
    excel: ExcelConfig = field(default_factory=ExcelConfig)

    # Output settings (from existing API)
    write_jsonl: bool = True
    write_txt: bool = False
    write_markdown: bool = False
    jsonl_filename: str = "results.jsonl"

    # Docling settings
    use_docling: bool = False  # If True, use Docling for parsing instead of individual handlers

    @classmethod
    def default(cls) -> 'PreParserConfig':
        """
        Create a default configuration.

        Returns:
            PreParserConfig with all default settings
        """
        return cls()

    @classmethod
    def with_parallel(cls, num_workers: Optional[int] = None) -> 'PreParserConfig':
        """
        Create a configuration with parallel processing enabled.

        Args:
            num_workers: Number of worker processes (None = cpu_count() - 1)

        Returns:
            PreParserConfig with parallel processing enabled
        """
        return cls(
            parallel=ParallelConfig(enabled=True, num_workers=num_workers)
        )

    @classmethod
    def with_all_features(cls, num_workers: Optional[int] = None) -> 'PreParserConfig':
        """
        Create a configuration with all features enabled.

        Args:
            num_workers: Number of worker processes (None = cpu_count() - 1)

        Returns:
            PreParserConfig with all enhancements enabled
        """
        return cls(
            parallel=ParallelConfig(enabled=True, num_workers=num_workers),
            cleanup=CleanupConfig(enabled=True),
            pdf_ocr=PDFOCRConfig(extract_images=True),
            excel=ExcelConfig(extract_all_sheets=True)
        )

    @classmethod
    def with_docling(cls, write_jsonl: bool = False) -> 'PreParserConfig':
        """
        Create a configuration with Docling enabled for Markdown output.

        Args:
            write_jsonl: Whether to also write JSONL output (default: False)

        Returns:
            PreParserConfig with Docling enabled and Markdown output
        """
        return cls(
            use_docling=True,
            write_markdown=True,
            write_jsonl=write_jsonl,
            write_txt=False
        )
