"""
Detect value type when field name is ambiguous.

Uses value content heuristics:
- Looks like date? (contains /, -, year-like numbers)
- Looks like phone? (10-11 digits, specific patterns)
- Looks like boolean? (Y/N, Yes/No, True/False, 1/0)
- Looks like currency? ($, EUR, decimal with 2 places)
"""
import re
import logging
from typing import Optional

from .patterns import (
    DATE_LIKE_PATTERN,
    PHONE_LIKE_PATTERN,
    CURRENCY_LIKE_PATTERN,
    PERCENT_LIKE_PATTERN,
    TRUE_VALUES,
    FALSE_VALUES,
    NULL_VALUES,
    FIELD_PATTERNS
)
from .date_parser import is_valid_date_format
from .phone_parser import is_valid_phone_format


logger = logging.getLogger('value_normalizer')


def detect_field_type(field_name: str) -> Optional[str]:
    """
    Detect field type based on field name patterns.

    Args:
        field_name: The field name to analyze

    Returns:
        Field type string ('date', 'phone', 'boolean', etc.) or None
    """
    if not field_name:
        return None

    # Try matching against field name patterns (in priority order)
    # Order matters: numeric before currency, boolean before name, etc.
    pattern_priority = ['date', 'phone', 'numeric', 'currency', 'boolean', 'name', 'id', 'address']

    for field_type in pattern_priority:
        pattern = FIELD_PATTERNS.get(field_type)
        if pattern and pattern.match(field_name):
            return field_type

    return None


def detect_value_type(value: str) -> Optional[str]:
    """
    Detect value type based on content heuristics.

    Args:
        value: The value to analyze

    Returns:
        Value type string ('date', 'phone', 'boolean', etc.) or None
    """
    if not value or not isinstance(value, str):
        return None

    value = value.strip()

    if not value:
        return 'null'

    # Check for null values
    if value in NULL_VALUES:
        return 'null'

    # Check for boolean values
    if value in TRUE_VALUES or value in FALSE_VALUES:
        return 'boolean'

    # Check for date patterns
    if is_valid_date_format(value):
        return 'date'

    # Check for phone patterns
    if is_valid_phone_format(value):
        return 'phone'

    # Check for currency/percent patterns
    if CURRENCY_LIKE_PATTERN.match(value) and ('$' in value or '€' in value or '£' in value):
        return 'currency'

    if PERCENT_LIKE_PATTERN.match(value):
        return 'percent'

    # Check if it's all digits (ID/code)
    if value.isdigit():
        return 'id'

    # Check if it's all uppercase (likely a code)
    if value.isupper() and len(value) <= 10:
        return 'code'

    return None


def detect_type(field_name: str, value: str) -> str:
    """
    Detect the most appropriate type for a field/value pair.

    Uses field name as primary hint, falls back to value content.

    Args:
        field_name: The field name
        value: The field value

    Returns:
        Detected type string (defaults to 'generic' if unknown)
    """
    # Try field name first (more reliable)
    field_type = detect_field_type(field_name)
    if field_type:
        logger.debug(f"Detected type from field name '{field_name}': {field_type}")
        return field_type

    # Fall back to value content
    value_type = detect_value_type(value)
    if value_type:
        logger.debug(f"Detected type from value '{value}': {value_type}")
        return value_type

    # Default to generic
    return 'generic'
