"""Excel file handler with multi-sheet support."""

from pathlib import Path
from typing import List, Optional

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from .base import BaseHandler


class ExcelHandler(BaseHandler):
    """
    Handler for Excel files (.xlsx).

    Extracts:
    - All sheets (with sheet name headers)
    - Column headers from first row
    - Empty cells marked as <empty>
    - Formulas evaluated to their values

    Example output:
        --- Sheet: Sheet1 ---
        Name: John Doe
        Age: 30
        Email: <empty>

        Name: Jane Smith
        Age: 25
        Email: jane@example.com

        --- Sheet: Sheet2 ---
        ...
    """

    SUPPORTED_EXTENSIONS = {'.xlsx'}

    def __init__(
        self,
        extract_all_sheets: bool = True,
        include_sheet_headers: bool = True,
        empty_cell_marker: str = "<empty>"
    ):
        """
        Initialize Excel handler.

        Args:
            extract_all_sheets: Whether to extract all sheets (default: True)
            include_sheet_headers: Whether to include sheet name headers (default: True)
            empty_cell_marker: Text for empty cells (default: "<empty>")
        """
        self.extract_all_sheets = extract_all_sheets
        self.include_sheet_headers = include_sheet_headers
        self.empty_cell_marker = empty_cell_marker

    def process(self, file_path: Path) -> str:
        """
        Process Excel file and extract structured text.

        Args:
            file_path: Path to Excel file

        Returns:
            Extracted text with sheet headers and key-value pairs

        Raises:
            Exception: If Excel file cannot be opened or read
        """
        self.validate_file(file_path)

        # Load workbook (data_only=True evaluates formulas)
        workbook = load_workbook(file_path, data_only=True, read_only=True)
        try:
            sections: List[str] = []

            # Get sheets to process
            if self.extract_all_sheets:
                sheets = workbook.worksheets
            else:
                sheets = [workbook.active] if workbook.active else []

            for sheet in sheets:
                sheet_text = self._process_sheet(sheet)
                if sheet_text:
                    sections.append(sheet_text)

            return '\n\n'.join(sections)
        finally:
            workbook.close()

    def _process_sheet(self, sheet: Worksheet) -> str:
        """
        Process a single Excel sheet.

        Args:
            sheet: openpyxl Worksheet object

        Returns:
            Formatted sheet content with headers and data
        """
        sections: List[str] = []

        # Add sheet header
        if self.include_sheet_headers:
            sections.append(f"--- Sheet: {sheet.title} ---")

        # Get all rows as values
        rows = list(sheet.iter_rows(values_only=True))

        if not rows:
            return '\n'.join(sections)

        # First row is headers
        headers = rows[0] if rows else []
        data_rows = rows[1:] if len(rows) > 1 else []

        # Validate headers exist
        if not headers or all(h is None for h in headers):
            # No headers found - treat as plain data
            for row in rows:
                row_text = self._format_row_without_headers(row)
                if row_text:
                    sections.append(row_text)
            return '\n\n'.join(sections)

        # Process data rows with headers
        for row in data_rows:
            # Skip completely empty rows
            if not row or all(cell is None or str(cell).strip() == '' for cell in row):
                continue

            row_text = self._format_row_with_headers(headers, row)
            if row_text:
                sections.append(row_text)

        return '\n\n'.join(sections)

    def _format_row_with_headers(
        self,
        headers: tuple,
        row: tuple
    ) -> str:
        """
        Format a data row using column headers.

        Args:
            headers: Tuple of column headers
            row: Tuple of cell values

        Returns:
            Formatted text with header: value pairs
        """
        lines: List[str] = []

        for header, value in zip(headers, row):
            # Skip if header is None or empty
            if header is None or str(header).strip() == '':
                continue

            # Format value
            if value is None or str(value).strip() == '':
                formatted_value = self.empty_cell_marker
            else:
                formatted_value = str(value).strip()

            lines.append(f"{str(header).strip()}: {formatted_value}")

        return '\n'.join(lines)

    def _format_row_without_headers(self, row: tuple) -> str:
        """
        Format a row without headers (fallback for headerless sheets).

        Args:
            row: Tuple of cell values

        Returns:
            Formatted text with cell values
        """
        # Skip completely empty rows
        if not row or all(cell is None or str(cell).strip() == '' for cell in row):
            return ''

        # Format as comma-separated values
        values = []
        for cell in row:
            if cell is None or str(cell).strip() == '':
                values.append(self.empty_cell_marker)
            else:
                values.append(str(cell).strip())

        return ', '.join(values)
