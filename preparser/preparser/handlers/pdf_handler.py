"""PDF file handler with pdfplumber and embedded image OCR."""

import io
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import pdfplumber
from PIL import Image
import pytesseract

from .base import BaseHandler
from ..models import ProcessedChunk
from ..utils import extract_document_metadata, generate_chunk_id

logger = logging.getLogger(__name__)


class PDFHandler(BaseHandler):
    """
    Handler for PDF files with hybrid text + OCR extraction.

    Extracts:
    - Text content with page markers (--- Page N ---)
    - Font-size based heading detection
    - Tables (markdown format)
    - Embedded images via OCR (optional)

    The embedded image OCR feature detects images within PDF pages
    and runs Tesseract OCR on them, merging the results with the
    regular PDF text extraction.
    """

    SUPPORTED_EXTENSIONS = {'.pdf'}

    def __init__(
        self,
        extract_images: bool = True,
        ocr_language: str = 'eng',
        min_image_size: int = 100,
        log_image_failures: bool = True
    ):
        """
        Initialize PDF handler.

        Args:
            extract_images: Whether to extract and OCR embedded images
            ocr_language: Tesseract language code for OCR
            min_image_size: Minimum image size (width * height) to process
            log_image_failures: Whether to log individual image OCR failures
        """
        self.extract_images = extract_images
        self.ocr_language = ocr_language
        self.min_image_size = min_image_size
        self.log_image_failures = log_image_failures

    def process(self, file_path: Path) -> str:
        """
        Process PDF file and extract text with structure.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text with page markers and formatting

        Raises:
            Exception: If PDF cannot be opened or read
        """
        self.validate_file(file_path)

        sections: List[str] = []

        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                sections.append(f"--- Page {page_num} ---")

                # Extract text
                text = page.extract_text()
                if text:
                    # Process text with font heuristics if available
                    formatted_text = self._format_with_font_heuristics(page, text)
                    sections.append(formatted_text)

                # Extract tables
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        table_text = self._format_table(table)
                        if table_text:
                            sections.append(f"\n{table_text}")

                # Extract and OCR embedded images (if enabled)
                if self.extract_images:
                    image_texts = self._extract_page_images(page, page_num)
                    if image_texts:
                        sections.append("\n[Embedded Images]")
                        sections.extend(image_texts)

        return '\n\n'.join(sections)

    def process_to_chunks(self, file_path: Path) -> List[ProcessedChunk]:
        """
        Process PDF and return one chunk per page with metadata.

        Args:
            file_path: Path to PDF file

        Returns:
            List of ProcessedChunk objects, one per page

        Raises:
            Exception: If PDF cannot be opened or read
        """
        self.validate_file(file_path)

        # Extract document metadata from filename
        doc_metadata = extract_document_metadata(file_path)
        chunks = []

        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_sections = []

                # Extract text
                text = page.extract_text()
                if text:
                    formatted_text = self._format_with_font_heuristics(page, text)
                    page_sections.append(formatted_text)

                # Extract tables
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        table_text = self._format_table(table)
                        if table_text:
                            page_sections.append(f"\n{table_text}")

                # Extract and OCR embedded images (if enabled)
                if self.extract_images:
                    image_texts = self._extract_page_images(page, page_num)
                    if image_texts:
                        page_sections.append("\n[Embedded Images]")
                        page_sections.extend(image_texts)

                # Combine page content
                page_text = '\n\n'.join(page_sections)

                # Extract section title (first heading on page)
                section_title = self._extract_first_heading(page_text)

                # Determine content types present on this page
                content_tags = []
                if text:
                    content_tags.append("text")
                if tables:
                    content_tags.append("table")
                if self.extract_images and image_texts:
                    content_tags.append("image")

                # Create chunk for this page
                chunk = ProcessedChunk(
                    document_id=doc_metadata["document_id"],
                    source_identifier=doc_metadata["source_identifier"],
                    chunk_id=generate_chunk_id(doc_metadata["document_id"], page_num=page_num),
                    text=page_text,
                    page_number=page_num,
                    section_title=section_title,
                    content_type="mixed" if len(content_tags) > 1 else (content_tags[0] if content_tags else "text"),
                    file_type=doc_metadata.get("file_type"),
                    timestamp=doc_metadata.get("timestamp"),
                    tags=content_tags,
                    metadata={
                        "full_path": str(file_path),
                        "total_pages": len(pdf.pages)
                    }
                )

                chunks.append(chunk)

        return chunks

    def _extract_first_heading(self, text: str) -> Optional[str]:
        """
        Extract the first heading from formatted text.

        Args:
            text: Formatted text with markdown headings

        Returns:
            First heading text or None
        """
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            # Look for markdown-style headings
            if line.startswith('# ') or line.startswith('## '):
                # Remove markdown markers and return
                return line.lstrip('#').strip()
        return None

    def _format_with_font_heuristics(self, page: Any, text: str) -> str:
        """
        Format text using font size heuristics to identify headings.

        Args:
            page: pdfplumber page object
            text: Raw extracted text

        Returns:
            Formatted text with heading markers
        """
        try:
            # Extract characters with font information
            chars = page.chars

            if not chars:
                return text

            # Group characters by line and analyze font sizes
            lines = self._group_by_line(chars)
            formatted_lines = []

            for line_data in lines:
                avg_size = line_data['avg_size']
                line_text = line_data['text']

                # Heuristic: Lines with larger fonts are likely headings
                # Typical body text is ~10-12pt, headings are ~14-24pt
                # Larger fonts = more important (H1), medium fonts = less important (H2)
                if avg_size > 14:
                    formatted_lines.append(f"\n# {line_text}")  # Primary heading
                elif avg_size > 12:
                    formatted_lines.append(f"\n## {line_text}")  # Secondary heading
                else:
                    formatted_lines.append(line_text)

            return '\n'.join(formatted_lines) if formatted_lines else text

        except Exception:
            # Fallback to plain text if font analysis fails
            return text

    def _group_by_line(self, chars: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group characters into lines and calculate average font size per line.

        Args:
            chars: List of character dictionaries from pdfplumber

        Returns:
            List of line data with text and average font size
        """
        lines = []
        current_line = []
        current_y = None
        tolerance = 2  # Y-coordinate tolerance for same line

        for char in chars:
            y = char.get('top', 0)
            size = char.get('size', 10)
            text = char.get('text', '')

            if current_y is None or abs(y - current_y) <= tolerance:
                current_line.append({'text': text, 'size': size})
                current_y = y
            else:
                # New line detected
                if current_line:
                    lines.append(self._finalize_line(current_line))
                current_line = [{'text': text, 'size': size}]
                current_y = y

        # Add last line
        if current_line:
            lines.append(self._finalize_line(current_line))

        return lines

    def _finalize_line(self, line_chars: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Finalize a line by joining characters and calculating average size.

        Args:
            line_chars: List of character data for the line

        Returns:
            Dictionary with 'text' and 'avg_size'
        """
        text = ''.join(c['text'] for c in line_chars)
        avg_size = sum(c['size'] for c in line_chars) / len(line_chars)

        return {'text': text.strip(), 'avg_size': avg_size}

    def _extract_page_images(self, page: Any, page_num: int) -> List[str]:
        """
        Extract and OCR embedded images from a PDF page.

        Args:
            page: pdfplumber page object
            page_num: Page number (for logging)

        Returns:
            List of OCR text from images
        """
        image_texts: List[str] = []

        try:
            # Get images from page
            if not hasattr(page, 'images') or not page.images:
                return image_texts

            for img_index, img_info in enumerate(page.images):
                try:
                    # Extract image data
                    image_text = self._ocr_image_from_page(page, img_info, page_num, img_index)
                    if image_text:
                        image_texts.append(f"Image {img_index + 1}: {image_text}")

                except Exception as e:
                    if self.log_image_failures:
                        logger.warning(
                            f"Failed to OCR image {img_index + 1} on page {page_num}: {e}"
                        )

        except Exception as e:
            if self.log_image_failures:
                logger.warning(f"Failed to extract images from page {page_num}: {e}")

        return image_texts

    def _ocr_image_from_page(
        self,
        page: Any,
        img_info: Dict[str, Any],
        page_num: int,
        img_index: int
    ) -> Optional[str]:
        """
        Extract and OCR a single image from a PDF page.

        Args:
            page: pdfplumber page object
            img_info: Image information dictionary
            page_num: Page number (for logging)
            img_index: Image index on page (for logging)

        Returns:
            OCR text or None if extraction fails
        """
        try:
            # Get image dimensions
            width = img_info.get('width', 0)
            height = img_info.get('height', 0)

            # Skip small images (likely decorative elements)
            if width * height < self.min_image_size:
                return None

            # Convert page to image and crop to image bounds
            # pdfplumber doesn't directly expose image bytes, so we need to:
            # 1. Convert the entire page to an image
            # 2. Crop to the image bounds
            page_image = page.to_image(resolution=150)
            pil_image = page_image.original

            # Get image bbox (coordinates on page)
            x0 = img_info.get('x0', 0)
            y0 = img_info.get('top', 0)
            x1 = img_info.get('x1', x0 + width)
            y1 = img_info.get('bottom', y0 + height)

            # Crop image from page
            # Scale coordinates from PDF points to image pixels
            scale_x = pil_image.width / page.width
            scale_y = pil_image.height / page.height

            crop_box = (
                int(x0 * scale_x),
                int(y0 * scale_y),
                int(x1 * scale_x),
                int(y1 * scale_y)
            )

            cropped_image = pil_image.crop(crop_box)

            # Perform OCR
            text = pytesseract.image_to_string(cropped_image, lang=self.ocr_language)

            # Clean and return
            cleaned_text = text.strip()
            return cleaned_text if cleaned_text else None

        except Exception as e:
            if self.log_image_failures:
                logger.debug(
                    f"Error OCRing image {img_index + 1} on page {page_num}: {e}"
                )
            return None

    def _format_table(self, table: List[List[str]]) -> str:
        """
        Format table as markdown-style text.

        Args:
            table: 2D list representing table data

        Returns:
            Formatted table string
        """
        if not table:
            return ''

        rows = []
        for i, row in enumerate(table):
            # Clean cells
            cells = [str(cell).strip() if cell else '' for cell in row]
            rows.append(' | '.join(cells))

            # Add separator after first row (header)
            if i == 0:
                rows.append(' | '.join(['---'] * len(cells)))

        return '\n'.join(rows)
