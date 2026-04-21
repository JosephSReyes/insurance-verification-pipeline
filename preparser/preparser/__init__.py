"""
PreParser - Insurance file preprocessor for LLM consumption.

Extracts text from multiple file formats into structured JSONL format optimized for LLMs.

Supported formats:
- JSON, XML (flattened to dotted notation)
- HTML, PDF, Word (.docx), Excel (.xlsx)
- Images (PNG, JPG, JPEG, TIFF, BMP) via OCR

Features:
- Parallel processing for faster throughput
- Text cleanup to remove OCR/PDF artifacts
- PDF+OCR hybrid extraction (text + embedded images)
- Configurable via PreParserConfig

Example usage:
    from preparser import process_folder, PreParserConfig

    # Basic usage
    result = process_folder(
        input_dir=r"C:\path\to\patient\files",
        output_dir=r"C:\path\to\output"
    )

    # Advanced usage with parallel processing
    config = PreParserConfig.with_parallel(num_workers=4)
    result = process_folder(
        input_dir=r"C:\path\to\patient\files",
        output_dir=r"C:\path\to\output",
        config=config
    )

    print(f"Processed {result['successful']} files successfully")
"""

__version__ = "0.2.0"

import logging
from pathlib import Path
from typing import Dict, Any, Optional

from .core import FileProcessor
from .config import PreParserConfig, ParallelConfig, CleanupConfig, PDFOCRConfig, ExcelConfig
from .utils import setup_logger


def process_folder(
    input_dir: str,
    output_dir: str = "outputs",
    config: Optional[PreParserConfig] = None,
    recursive: bool = True,
    log_level: int = logging.INFO,
    log_file: str = None
) -> Dict[str, Any]:
    """
    Process all supported files in a folder and extract text.

    This is the main entry point for the PreParser library.

    Supported file types:
    - JSON (.json), XML (.xml) - Flattened to dotted notation
    - HTML (.html, .htm) - Extracted text with structure
    - PDF (.pdf) - Text extraction with page markers + embedded image OCR
    - Word (.docx) - Plain text extraction
    - Excel (.xlsx) - All sheets with headers
    - Images (.png, .jpg, .jpeg, .tiff, .bmp) - OCR text extraction

    Features:
    - Parallel processing (configurable via PreParserConfig)
    - Text cleanup to remove OCR/PDF artifacts (enabled by default)
    - PDF+OCR hybrid extraction (extracts and OCRs embedded images)

    Output structure:
    - Creates a subdirectory named after the input folder
    - Writes results.jsonl with one JSON object per processed file
    - Optionally writes individual .txt files for debugging

    Args:
        input_dir: Path to directory containing files to process
        output_dir: Base output directory (default: "outputs")
        config: PreParserConfig object (default: PreParserConfig.default())
                Use PreParserConfig.with_parallel() to enable parallel processing
                Use PreParserConfig.with_all_features() for all enhancements
        recursive: Process subdirectories recursively (default: True)
        log_level: Logging level (default: INFO)
        log_file: Optional log file path (default: None)

    Returns:
        Dictionary with processing results:
        {
            "total_files": int,
            "successful": int,
            "failed": int,
            "errors": [{"file_path": str, "error_type": str, "error_message": str}, ...],
            "output_path": str
        }

    Raises:
        ValueError: If input directory doesn't exist

    Examples:
        # Basic usage (sequential, with text cleanup)
        >>> result = process_folder(
        ...     input_dir=r"C:\data\PATIENT_ABC_2025-01-01",
        ...     output_dir=r"C:\outputs"
        ... )

        # Parallel processing with 4 workers
        >>> config = PreParserConfig.with_parallel(num_workers=4)
        >>> result = process_folder(
        ...     input_dir=r"C:\data\PATIENT_ABC_2025-01-01",
        ...     output_dir=r"C:\outputs",
        ...     config=config
        ... )

        # All features enabled (parallel + cleanup + PDF OCR)
        >>> config = PreParserConfig.with_all_features(num_workers=8)
        >>> result = process_folder(
        ...     input_dir=r"C:\data\PATIENT_ABC_2025-01-01",
        ...     output_dir=r"C:\outputs",
        ...     config=config
        ... )

        # Custom configuration
        >>> from preparser import PreParserConfig, ParallelConfig, CleanupConfig
        >>> config = PreParserConfig(
        ...     parallel=ParallelConfig(enabled=True, num_workers=4),
        ...     cleanup=CleanupConfig(enabled=True),
        ...     write_txt=True  # Also write individual .txt files
        ... )
        >>> result = process_folder(
        ...     input_dir=r"C:\data\PATIENT_ABC_2025-01-01",
        ...     output_dir=r"C:\outputs",
        ...     config=config
        ... )

        >>> print(f"Success: {result['successful']}, Failed: {result['failed']}")
    """
    # Use default config if none provided
    if config is None:
        config = PreParserConfig.default()

    # Setup logging
    logger = setup_logger(name="preparser", level=log_level, log_file=log_file)

    # Create processor
    processor = FileProcessor(config=config, logger=logger)

    # Process folder
    result = processor.process_folder(
        input_dir=input_dir,
        output_dir=output_dir,
        recursive=recursive
    )

    # Convert to dictionary for return
    return result.to_dict()


__all__ = [
    "process_folder",
    "PreParserConfig",
    "ParallelConfig",
    "CleanupConfig",
    "PDFOCRConfig",
    "ExcelConfig",
]
