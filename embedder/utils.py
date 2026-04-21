"""
Utility functions for the Embedder.
"""
import json
import logging
import yaml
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
    return logging.getLogger('embedder')


def load_config(config_path: Path) -> Dict[str, Any]:
    """
    Load YAML configuration file.

    Args:
        config_path: Path to YAML config file

    Returns:
        Configuration dictionary
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def read_jsonl(file_path: Path) -> Iterator[Dict[str, Any]]:
    """
    Read JSONL file and yield parsed objects.

    Args:
        file_path: Path to JSONL file

    Yields:
        Parsed JSON objects (chunks)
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


def chunk_to_text(chunk: Dict[str, Any]) -> str:
    """
    Convert a chunk dictionary to a single text string for embedding.

    Args:
        chunk: Chunk dictionary with 'lines' field

    Returns:
        Concatenated text from all lines
    """
    lines = chunk.get('lines', [])
    return '\n'.join(lines)
