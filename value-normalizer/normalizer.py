"""
Value normalizer - applies formatting rules to field values.

Normalizes extracted field values based on field name patterns and value content.
"""
import re
import logging
import unicodedata
from typing import Dict, Any, Optional, Union

from helpers.date_parser import parse_date, is_valid_date_format
from helpers.phone_parser import parse_phone, is_valid_phone_format
from helpers.type_detector import detect_type
from helpers.patterns import (
    NULL_VALUES,
    TRUE_VALUES,
    FALSE_VALUES,
    NUMBER_FORMATTING_CHARS,
    CURRENCY_SYMBOLS,
    PERCENT_SYMBOL,
    FIELD_PATTERNS
)


logger = logging.getLogger('value_normalizer')


class ValueNormalizer:
    """
    Normalizes extracted field values based on field name patterns and value content.

    Normalization rules:
    - Whitespace: Trim and collapse multiple spaces
    - Nulls: Convert empty/placeholder values to null
    - Dates: Convert to ISO 8601 (YYYY-MM-DD)
    - Phone numbers: Remove formatting, standardize
    - Booleans: Convert to JSON boolean (true/false)
    - Currency: Strip symbols, normalize decimals
    - Names: Title case
    - Codes/IDs: Uppercase (for codes), preserve format (for IDs)
    - Numbers: Remove formatting, preserve leading zeros
    """

    def __init__(self):
        """Initialize the normalizer."""
        pass

    def normalize_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize a single JSONL entry.

        Only modifies the 'value' field. All other fields (field, source_file,
        source_line, confidence) are preserved unchanged.

        Args:
            entry: Extracted field entry dict

        Returns:
            Entry with normalized value
        """
        result = entry.copy()

        field_name = entry.get('field', '')
        original_value = entry.get('value')

        # Skip None values
        if original_value is None:
            return result

        # Convert to string for processing
        value_str = str(original_value)

        try:
            normalized_value = self.normalize_value(field_name, value_str)
            result['value'] = normalized_value

            # Log if value changed
            if normalized_value != original_value:
                logger.debug(f"Normalized {field_name}: '{original_value}' → '{normalized_value}'")

        except Exception as e:
            logger.warning(f"Failed to normalize {field_name}='{original_value}': {e}")
            # Keep original value on error

        return result

    def normalize_value(self, field_name: str, value: str) -> Optional[Union[str, bool]]:
        """
        Main normalization entry point.

        Routes to specific normalizer based on field name and value content.

        Args:
            field_name: The field name (used for type detection)
            value: The value to normalize

        Returns:
            Normalized value (may be string, bool, int, float, or None)
        """
        # Step 1: Normalize whitespace (always)
        value = self._normalize_whitespace(value)

        # Step 2: Check for null values
        if self._is_null_value(value):
            return None

        # Step 3: Detect field type
        field_type = detect_type(field_name, value)

        # Step 4: Apply type-specific normalization
        if field_type == 'date':
            return self._normalize_date(field_name, value)
        elif field_type == 'phone':
            return self._normalize_phone(value)
        elif field_type == 'boolean':
            return self._normalize_boolean(value)
        elif field_type == 'numeric':
            return self._normalize_numeric(value)
        elif field_type == 'currency':
            return self._normalize_currency(value)
        elif field_type == 'percent':
            return self._normalize_percent(value)
        elif field_type == 'name':
            return self._normalize_name(value)
        elif field_type in ('id', 'code'):
            return self._normalize_id_or_code(field_name, value)
        elif field_type == 'null':
            return None
        else:
            # Generic normalization
            return self._normalize_generic(value)

    def _normalize_whitespace(self, value: str) -> str:
        """
        Trim and collapse whitespace.

        Removes:
        - Leading/trailing spaces
        - Tabs, newlines
        - Invisible Unicode characters
        - Multiple spaces → single space

        Args:
            value: String to normalize

        Returns:
            Whitespace-normalized string
        """
        if not value:
            return value

        # Remove invisible Unicode characters (control characters, zero-width spaces, etc.)
        value = ''.join(char for char in value
                       if unicodedata.category(char) not in ('Cc', 'Cf', 'Cs', 'Co', 'Cn'))

        # Replace tabs and newlines with spaces
        value = value.replace('\t', ' ').replace('\n', ' ').replace('\r', ' ')

        # Collapse multiple spaces to single space
        value = re.sub(r'\s+', ' ', value)

        # Trim leading/trailing whitespace
        value = value.strip()

        return value

    def _is_null_value(self, value: str) -> bool:
        """
        Check if value represents null/empty/placeholder.

        Args:
            value: String to check

        Returns:
            True if value should be converted to null
        """
        if not value:
            return True

        # Check against known null representations
        return value in NULL_VALUES

    def _normalize_date(self, field_name: str, value: str) -> Optional[str]:
        """
        Normalize date values to ISO 8601 (YYYY-MM-DD).

        Args:
            field_name: Field name for context
            value: Date string to normalize

        Returns:
            ISO 8601 date string or original value if unparseable
        """
        parsed = parse_date(value, field_name)
        if parsed:
            return parsed

        # If parse fails, return original (cleaned)
        logger.debug(f"Could not parse date '{value}' in field '{field_name}', keeping original")
        return value

    def _normalize_phone(self, value: str) -> Optional[str]:
        """
        Normalize phone numbers.

        Removes formatting, preserves extensions.

        Args:
            value: Phone number string

        Returns:
            Normalized phone number or original if unparseable
        """
        parsed = parse_phone(value)
        if parsed:
            return parsed

        # If parse fails, return original (cleaned)
        return value

    def _normalize_boolean(self, value: str) -> Union[bool, str]:
        """
        Normalize boolean values to JSON boolean (true/false).

        Args:
            value: Boolean representation string

        Returns:
            Python boolean (True/False) or original value if not a recognized boolean
        """
        if value in TRUE_VALUES:
            return True
        elif value in FALSE_VALUES:
            return False
        else:
            # Not a recognized boolean, return original
            return value

    def _normalize_numeric(self, value: str) -> str:
        """
        Normalize numeric values (ages, counts, limits, etc.).

        Preserves the value as-is (already cleaned by whitespace normalization).
        Does NOT convert to int/float to preserve leading zeros and formatting.

        Args:
            value: Numeric string

        Returns:
            Cleaned numeric string
        """
        # Numeric values are already cleaned by whitespace normalization
        # Keep as string to preserve leading zeros (e.g., "02" for tooth numbers)
        return value

    def _normalize_currency(self, value: str) -> str:
        """
        Normalize currency values.

        Strips currency symbols ($, €, £, ¥), preserves numbers.

        Args:
            value: Currency string

        Returns:
            Numeric string without symbols
        """
        # Remove currency symbols
        result = re.sub(CURRENCY_SYMBOLS, '', value)

        # Trim whitespace
        result = result.strip()

        return result

    def _normalize_percent(self, value: str) -> str:
        """
        Normalize percentage values.

        Strips % symbol, preserves number.

        Args:
            value: Percentage string (e.g., "100%")

        Returns:
            Numeric string without % symbol
        """
        # Remove % symbol
        result = re.sub(PERCENT_SYMBOL, '', value)

        # Trim whitespace
        result = result.strip()

        return result

    def _normalize_name(self, value: str) -> str:
        """
        Normalize person/place names to Title Case.

        Handles special cases like "O'Connor", "McDonald", etc.

        Args:
            value: Name string

        Returns:
            Title-cased name
        """
        if not value:
            return value

        # Basic title case
        result = value.title()

        # Handle special cases with apostrophes (O'Connor, D'Angelo)
        result = re.sub(r"(\w)'(\w)", lambda m: m.group(1) + "'" + m.group(2).upper(), result)

        return result

    def _normalize_id_or_code(self, field_name: str, value: str) -> str:
        """
        Normalize ID and code values.

        For codes: Convert to UPPERCASE
        For IDs: Preserve format, just clean whitespace

        Args:
            field_name: Field name for detection
            value: ID or code string

        Returns:
            Normalized ID/code
        """
        # Check if it's a code field (should be uppercase)
        if 'code' in field_name.lower() and not value.isdigit():
            return value.upper()

        # For IDs, preserve original case/format (already cleaned by whitespace normalization)
        return value

    def _normalize_generic(self, value: str) -> str:
        """
        Generic normalization for unrecognized types.

        Just returns the whitespace-normalized value.

        Args:
            value: String to normalize

        Returns:
            Whitespace-normalized string
        """
        # Whitespace normalization already applied
        return value
