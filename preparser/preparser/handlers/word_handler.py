"""Word document handler with plain text extraction."""

from pathlib import Path
from typing import List

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from .base import BaseHandler


class WordHandler(BaseHandler):
    """
    Handler for Word documents (.docx).

    Extracts plain text content:
    - Paragraphs (preserving order)
    - Headings (with # markers based on style)
    - Tables (markdown-style formatting)
    - List items

    Does NOT preserve:
    - Formatting (bold, italic, colors)
    - Images
    - Headers/footers
    - Comments/track changes

    Example output:
        # Document Title

        This is a paragraph of text.

        ## Section Heading

        More content here.

        | Column 1 | Column 2 |
        | --- | --- |
        | Data 1 | Data 2 |
    """

    SUPPORTED_EXTENSIONS = {'.docx'}

    def process(self, file_path: Path) -> str:
        """
        Process Word document and extract plain text.

        Args:
            file_path: Path to Word document

        Returns:
            Extracted plain text with structure preserved

        Raises:
            Exception: If Word document cannot be opened or read
        """
        self.validate_file(file_path)

        doc = Document(file_path)
        sections: List[str] = []

        # Process paragraphs and tables in document order
        for element in doc.element.body:
            # Check if element is a paragraph
            if element.tag.endswith('p'):
                paragraph = self._get_paragraph_from_element(doc, element)
                if paragraph:
                    para_text = self._format_paragraph(paragraph)
                    if para_text:
                        sections.append(para_text)

            # Check if element is a table
            elif element.tag.endswith('tbl'):
                table = self._get_table_from_element(doc, element)
                if table:
                    table_text = self._format_table(table)
                    if table_text:
                        sections.append(table_text)

        return '\n\n'.join(sections)

    def _get_paragraph_from_element(self, doc: Document, element) -> Paragraph:
        """
        Get Paragraph object from XML element.

        Args:
            doc: Document object
            element: XML element

        Returns:
            Paragraph object or None
        """
        for paragraph in doc.paragraphs:
            if paragraph._element == element:
                return paragraph
        return None

    def _get_table_from_element(self, doc: Document, element) -> Table:
        """
        Get Table object from XML element.

        Args:
            doc: Document object
            element: XML element

        Returns:
            Table object or None
        """
        for table in doc.tables:
            if table._element == element:
                return table
        return None

    def _format_paragraph(self, paragraph: Paragraph) -> str:
        """
        Format a paragraph with heading detection.

        Args:
            paragraph: Paragraph object

        Returns:
            Formatted paragraph text
        """
        text = paragraph.text.strip()
        if not text:
            return ''

        # Detect heading styles
        style_name = paragraph.style.name.lower() if paragraph.style else ''

        # Map heading styles to markdown
        if 'heading 1' in style_name:
            return f"# {text}"
        elif 'heading 2' in style_name:
            return f"## {text}"
        elif 'heading 3' in style_name:
            return f"### {text}"
        elif 'heading 4' in style_name:
            return f"#### {text}"
        elif 'heading 5' in style_name:
            return f"##### {text}"
        elif 'heading 6' in style_name:
            return f"###### {text}"
        elif 'title' in style_name:
            return f"# {text}"
        elif 'subtitle' in style_name:
            return f"## {text}"
        else:
            return text

    def _format_table(self, table: Table) -> str:
        """
        Format table as markdown-style text.

        Args:
            table: Table object

        Returns:
            Formatted table string
        """
        if not table.rows:
            return ''

        rows: List[str] = []

        for i, row in enumerate(table.rows):
            # Extract cell text
            cells = [cell.text.strip() if cell.text else '' for cell in row.cells]

            # Format as pipe-separated
            rows.append(' | '.join(cells))

            # Add separator after first row (header)
            if i == 0 and len(cells) > 0:
                rows.append(' | '.join(['---'] * len(cells)))

        return '\n'.join(rows)
