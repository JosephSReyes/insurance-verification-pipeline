"""HTML file handler with BeautifulSoup4."""

from pathlib import Path
from typing import List

from bs4 import BeautifulSoup, Tag

from .base import BaseHandler
from ..models import ProcessedChunk
from ..utils import extract_document_metadata, generate_chunk_id
from ..chunking import SemanticChunker


class HTMLHandler(BaseHandler):
    """
    Handler for HTML files.

    Extracts text content from HTML while preserving structure:
    - Headings (h1-h6)
    - Paragraphs (p)
    - Lists (ul, ol)
    - Tables (as markdown-style)
    - Meta tags and title

    Ignores: script, style, nav elements
    """

    SUPPORTED_EXTENSIONS = {'.html', '.htm'}

    def process(self, file_path: Path) -> str:
        """
        Process HTML file and extract structured text.

        Args:
            file_path: Path to HTML file

        Returns:
            Extracted and formatted text content

        Raises:
            Exception: If file cannot be parsed
        """
        self.validate_file(file_path)

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html_content = f.read()

        soup = BeautifulSoup(html_content, 'lxml')

        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer']):
            element.decompose()

        sections: List[str] = []

        # Extract title and meta tags
        if soup.title:
            sections.append(f"Title: {soup.title.string}")

        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content')
            if name and content:
                sections.append(f"Meta {name}: {content}")

        # Extract headings
        for heading in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            level = heading.name[1]
            text = heading.get_text(strip=True)
            if text:
                sections.append(f"\n{'#' * int(level)} {text}")

        # Extract paragraphs
        for paragraph in soup.find_all('p'):
            text = paragraph.get_text(strip=True)
            if text:
                sections.append(f"\n{text}")

        # Extract lists
        for ul in soup.find_all(['ul', 'ol']):
            list_items = []
            for li in ul.find_all('li', recursive=False):
                text = li.get_text(strip=True)
                if text:
                    list_items.append(f"  - {text}")
            if list_items:
                sections.append('\n' + '\n'.join(list_items))

        # Extract tables
        for table in soup.find_all('table'):
            table_text = self._extract_table(table)
            if table_text:
                sections.append(f"\n{table_text}")

        return '\n'.join(sections)

    def process_to_chunks(self, file_path: Path) -> List[ProcessedChunk]:
        """
        Process HTML file and intelligently chunk by semantic boundaries.

        Uses intelligent chunking to split large HTML files at natural boundaries:
        - Section headers
        - Content blocks
        - Natural semantic breaks

        Args:
            file_path: Path to HTML file

        Returns:
            List of ProcessedChunk objects
        """
        self.validate_file(file_path)

        # Get extracted text
        text = self.process(file_path)

        # Extract document metadata
        doc_metadata = extract_document_metadata(file_path)

        # Use semantic chunker
        chunker = SemanticChunker(
            max_chunk_size=5000,
            min_chunk_size=100,
            respect_boundaries=True
        )

        text_chunks = chunker.chunk_text(text)

        # Convert to ProcessedChunk objects
        chunks = []
        for idx, text_chunk in enumerate(text_chunks):
            chunk = ProcessedChunk(
                document_id=doc_metadata["document_id"],
                source_identifier=doc_metadata["source_identifier"],
                chunk_id=generate_chunk_id(doc_metadata["document_id"], chunk_index=idx),
                text=text_chunk.text,
                section_title=text_chunk.section_title,
                content_type="web_content",
                file_type=doc_metadata.get("file_type"),
                timestamp=doc_metadata.get("timestamp"),
                tags=["html", "web"],
                metadata={
                    "full_path": str(file_path),
                    "chunk_index": idx,
                    "total_chunks": len(text_chunks)
                }
            )
            chunks.append(chunk)

        return chunks

    def _extract_table(self, table: Tag) -> str:
        """
        Extract table as markdown-style text.

        Args:
            table: BeautifulSoup table element

        Returns:
            Formatted table text
        """
        rows = []

        # Extract headers
        headers = []
        for th in table.find_all('th'):
            headers.append(th.get_text(strip=True))

        if headers:
            rows.append(' | '.join(headers))
            rows.append(' | '.join(['---'] * len(headers)))

        # Extract data rows
        for tr in table.find_all('tr'):
            cells = []
            for td in tr.find_all('td'):
                cells.append(td.get_text(strip=True))
            if cells:
                rows.append(' | '.join(cells))

        return '\n'.join(rows) if rows else ''
