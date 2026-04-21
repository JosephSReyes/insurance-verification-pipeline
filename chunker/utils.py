"""
Utility functions for the Chunker.
"""
import json
import logging
from pathlib import Path
from typing import Iterator, Dict, Any


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """
    Setup logging configuration.

    Args:
        level: Logging level (default: INFO)

    Returns:
        Configured logger instance
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger('chunker')


def read_text_lines(file_path: Path) -> Iterator[str]:
    """
    Read text file line by line.

    Args:
        file_path: Path to text file

    Yields:
        Individual lines (stripped of trailing whitespace)
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            stripped = line.rstrip('\n\r')
            if stripped:  # Skip empty lines
                yield stripped


def write_jsonl(file_path: Path, chunks: Iterator[Dict[str, Any]]) -> int:
    """
    Write chunks to JSONL file.

    Args:
        file_path: Output file path
        chunks: Iterator of chunk dictionaries

    Returns:
        Number of chunks written
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(file_path, 'w', encoding='utf-8') as f:
        for chunk in chunks:
            json.dump(chunk, f, ensure_ascii=False)
            f.write('\n')
            count += 1

    return count


def parse_line(line: str) -> tuple[str, str] | None:
    """
    Parse a 'field: value' line into field and value.

    Args:
        line: Line in format 'field: value'

    Returns:
        Tuple of (field, value) or None if invalid format
    """
    if ': ' not in line:
        return None

    field, value = line.split(': ', 1)
    return field.strip(), value.strip()
