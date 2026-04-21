"""
Simplifier - converts normalized field-value entries to simple text format.
"""
import logging
from typing import Dict, Any, Optional


logger = logging.getLogger('simplifier')


class Simplifier:
    """
    Simplifies normalized field-value entries to 'field: value' text format.

    Filters out entries with null values or missing fields.
    """

    def __init__(self):
        """Initialize the simplifier."""
        pass

    def should_include_entry(self, entry: Dict[str, Any]) -> bool:
        """
        Determine if entry should be included in output.

        Filters out:
        - Entries where 'value' is None/null
        - Entries where 'field' is missing or empty string
        - Entries where 'value' key is missing

        Args:
            entry: JSONL entry dict

        Returns:
            True if entry should be included in output
        """
        # Check if 'field' key exists and is not None or empty string
        field = entry.get('field')
        if field is None or field == '':
            logger.debug(f"Skipping entry with missing or empty field: {entry}")
            return False

        # Check if value is None/null (this handles both missing key and None value)
        value = entry.get('value')
        if value is None:
            logger.debug(f"Skipping entry with missing/null value for field '{field}'")
            return False

        return True

    def simplify_entry(self, entry: Dict[str, Any]) -> Optional[str]:
        """
        Simplify a single entry to 'field: value' format.

        Args:
            entry: JSONL entry dict with 'field' and 'value' keys

        Returns:
            Formatted string 'field: value' or None if entry should be skipped
        """
        if not self.should_include_entry(entry):
            return None

        field = entry['field']
        value = entry['value']

        # Convert value to string
        return f"{field}: {value}"
