"""Utility functions for PreParser."""

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Iterator, Set, Optional, Dict, Any
import sys


def setup_logger(
    name: str = "preparser",
    level: int = logging.INFO,
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    Set up a logger with console and optional file output.

    Args:
        name: Logger name
        level: Logging level (default: INFO)
        log_file: Optional file path for log output

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler with formatting
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.WARNING)
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)

    return logger


def discover_files(
    directory: Path,
    extensions: Set[str],
    recursive: bool = True,
    skip_patterns: Set[str] = None
) -> Iterator[Path]:
    """
    Discover files in a directory matching specified extensions.

    Args:
        directory: Directory to search
        extensions: Set of file extensions to include (e.g., {'.json', '.pdf'})
        recursive: Whether to search subdirectories (default: True)
        skip_patterns: Set of filename patterns to skip (e.g., {'.DS_Store', 'Thumbs.db'})

    Yields:
        Path objects for matching files

    Raises:
        ValueError: If directory doesn't exist
    """
    if not directory.exists():
        raise ValueError(f"Directory does not exist: {directory}")

    if not directory.is_dir():
        raise ValueError(f"Path is not a directory: {directory}")

    # Default skip patterns
    if skip_patterns is None:
        skip_patterns = {'.DS_Store', 'Thumbs.db', 'desktop.ini'}

    # Normalize extensions to lowercase with leading dot
    normalized_extensions = {
        ext.lower() if ext.startswith('.') else f'.{ext.lower()}'
        for ext in extensions
    }

    # Choose traversal method
    pattern = '**/*' if recursive else '*'

    for file_path in directory.glob(pattern):
        # Skip directories
        if not file_path.is_file():
            continue

        # Skip files matching skip patterns
        if file_path.name in skip_patterns:
            continue

        # Check extension match
        if file_path.suffix.lower() in normalized_extensions:
            yield file_path


def extract_patient_folder_name(input_dir: Path) -> str:
    """
    Extract the patient folder name from the input directory path.

    Args:
        input_dir: Input directory path

    Returns:
        Patient folder name (last component of path)

    Example:
        C:/downloads/JANE_DOE_TESTINS_FB_2025-01-01_00-00-00
        -> JANE_DOE_TESTINS_FB_2025-01-01_00-00-00
    """
    return input_dir.name


def get_file_size_mb(file_path: Path) -> float:
    """
    Get file size in megabytes.

    Args:
        file_path: Path to file

    Returns:
        File size in MB
    """
    return file_path.stat().st_size / (1024 * 1024)


def extract_timestamp_from_filename(filename: str) -> Optional[str]:
    """
    Extract ISO timestamp from filename pattern.

    Supports patterns like:
    - JANE_DOE_TESTINS_FB_2025-01-01_00-00-00
    - document_2024-01-15_10-30-45.pdf

    Args:
        filename: Filename to parse

    Returns:
        ISO 8601 formatted timestamp (YYYY-MM-DDTHH:MM:SS) or None if not found
    """
    # Pattern: YYYY-MM-DD_HH-MM-SS
    pattern = r'(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2})'
    match = re.search(pattern, filename)

    if match:
        year, month, day, hour, minute, second = match.groups()
        try:
            # Validate and format as ISO 8601
            dt = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second))
            return dt.isoformat()
        except ValueError:
            # Invalid date/time values
            return None

    return None


def extract_document_metadata(file_path: Path) -> Dict[str, Any]:
    """
    Extract metadata from file path and filename.

    Parses filenames like:
    - JANE_DOE_TESTINS_FB_2025-01-01_00-00-00.pdf

    Args:
        file_path: Path to file

    Returns:
        Dictionary with extracted metadata:
        - document_id: filename without extension
        - source_identifier: full filename
        - timestamp: ISO formatted timestamp (if found)
        - file_type: file extension without dot
    """
    filename = file_path.name
    stem = file_path.stem  # filename without extension

    metadata = {
        "document_id": stem,
        "source_identifier": filename,
        "file_type": file_path.suffix[1:] if file_path.suffix else None,
    }

    # Extract timestamp if present
    timestamp = extract_timestamp_from_filename(filename)
    if timestamp:
        metadata["timestamp"] = timestamp

    return metadata


def generate_chunk_id(document_id: str, page_num: Optional[int] = None, chunk_index: int = 0) -> str:
    """
    Generate a unique chunk ID.

    Args:
        document_id: Document identifier
        page_num: Page number (optional)
        chunk_index: Index of chunk within page/document

    Returns:
        Unique chunk ID string

    Examples:
        - generate_chunk_id("doc123", 1, 0) -> "doc123_p1_c0"
        - generate_chunk_id("doc123", None, 0) -> "doc123_c0"
    """
    if page_num is not None:
        return f"{document_id}_p{page_num}_c{chunk_index}"
    else:
        return f"{document_id}_c{chunk_index}"
