"""
Utility functions for FieldNormalizer.
"""
import json
import logging
from pathlib import Path
from typing import Iterator, Dict, Any


def setup_logging(level=logging.INFO) -> logging.Logger:
    """
    Setup logging configuration.

    Args:
        level: Logging level (default: INFO)

    Returns:
        Configured logger
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger('field_normalizer')


def read_jsonl(file_path: Path) -> Iterator[Dict[str, Any]]:
    """
    Read JSONL file and yield parsed objects.

    Args:
        file_path: Path to JSONL file

    Yields:
        Parsed JSON objects
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                logging.warning(f"Skipping invalid JSON at line {line_num}: {e}")


def write_jsonl(file_path: Path, entries: Iterator[Dict[str, Any]]) -> int:
    """
    Write entries to JSONL file.

    Args:
        file_path: Path to output JSONL file
        entries: Iterator of dict entries to write

    Returns:
        Number of entries written
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(file_path, 'w', encoding='utf-8') as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            count += 1

    return count
