"""
Utility functions for file I/O and logging.
"""
import json
import logging
from pathlib import Path
from typing import Iterator, Dict, Any


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Set up logging configuration."""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger('extractor')


def read_jsonl(file_path: Path) -> Iterator[Dict[str, Any]]:
    """
    Read a JSONL file line by line.

    Args:
        file_path: Path to the JSONL file

    Yields:
        Parsed JSON objects from each line
    """
    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                logging.warning(f"Failed to parse line {line_num} in {file_path}: {e}")


def write_jsonl(file_path: Path, records: Iterator[Dict[str, Any]]) -> int:
    """
    Write records to a JSONL file.

    Args:
        file_path: Path to the output JSONL file
        records: Iterator of dictionaries to write

    Returns:
        Number of records written
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(file_path, 'w', encoding='utf-8') as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')
            count += 1

    return count


def find_patient_folders(preparser_output_dir: Path) -> list[Path]:
    """
    Find all patient folders in the PreParser outputs directory.

    Args:
        preparser_output_dir: Path to PreParser outputs directory

    Returns:
        List of patient folder paths
    """
    if not preparser_output_dir.exists():
        raise FileNotFoundError(f"PreParser output directory not found: {preparser_output_dir}")

    patient_folders = []
    for item in preparser_output_dir.iterdir():
        if item.is_dir() and (item / 'results.jsonl').exists():
            patient_folders.append(item)

    return sorted(patient_folders)
