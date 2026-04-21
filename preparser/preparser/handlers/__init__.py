"""File handlers for different file types."""

from pathlib import Path
from typing import Dict, Optional

from .base import BaseHandler
from .json_handler import JSONHandler
from .html_handler import HTMLHandler
from .pdf_handler import PDFHandler
from .image_handler import ImageHandler
from .excel_handler import ExcelHandler
from .word_handler import WordHandler
from .xml_handler import XMLHandler


# Handler registry: maps file extensions to handler instances
HANDLERS: Dict[str, BaseHandler] = {
    # Text/structured formats
    '.json': JSONHandler(),
    '.xml': XMLHandler(),

    # Document formats
    '.html': HTMLHandler(),
    '.htm': HTMLHandler(),
    '.pdf': PDFHandler(),
    '.docx': WordHandler(),
    '.xlsx': ExcelHandler(),

    # Image formats
    '.png': ImageHandler(),
    '.jpg': ImageHandler(),
    '.jpeg': ImageHandler(),
    '.tiff': ImageHandler(),
    '.bmp': ImageHandler(),
}


def get_handler(file_path: Path) -> Optional[BaseHandler]:
    """
    Get appropriate handler for a file based on its extension.

    Args:
        file_path: Path to file

    Returns:
        Handler instance if supported, None otherwise
    """
    extension = file_path.suffix.lower()
    return HANDLERS.get(extension)


def get_supported_extensions() -> set:
    """
    Get set of all supported file extensions.

    Returns:
        Set of supported extensions (e.g., {'.json', '.pdf', ...})
    """
    return set(HANDLERS.keys())


__all__ = [
    'BaseHandler',
    'JSONHandler',
    'HTMLHandler',
    'PDFHandler',
    'ImageHandler',
    'ExcelHandler',
    'WordHandler',
    'XMLHandler',
    'HANDLERS',
    'get_handler',
    'get_supported_extensions',
]
