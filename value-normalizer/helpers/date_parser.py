"""
Date parsing and normalization.

Handles multiple input formats:
- ISO: 2024-01-15, 2024/01/15
- US: 01/15/2024, 01-15-2024, 1/15/24
- European: 15/01/2024, 15.01.2024
- Verbose: January 15, 2024, 15 Jan 2024

Output: Always ISO 8601 (YYYY-MM-DD)
"""
import re
import logging
from typing import Optional
from datetime import datetime
from dateutil import parser as dateutil_parser


logger = logging.getLogger('value_normalizer')

# Fast path: check if already ISO 8601
ISO_DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

# Common date formats to try (in priority order)
DATE_FORMATS = [
    '%Y-%m-%d',      # 1990-03-15 (ISO 8601 - already normalized)
    '%m/%d/%Y',      # 03/15/1990 (US format)
    '%m-%d-%Y',      # 07-26-1999
    '%Y/%m/%d',      # 1999/07/26
    '%d/%m/%Y',      # 26/07/1999 (European)
    '%d-%m-%Y',      # 26-07-1999
    '%m/%d/%y',      # 07/26/99 (2-digit year)
    '%d/%m/%y',      # 26/07/99
    '%Y%m%d',        # 19990726 (compact)
    '%B %d, %Y',     # July 26, 1999
    '%b %d, %Y',     # Jul 26, 1999
    '%d %B %Y',      # 26 July 1999
    '%d %b %Y',      # 26 Jul 1999
]


def parse_date(value: str, field_name: Optional[str] = None) -> Optional[str]:
    """
    Parse date value to ISO 8601 format (YYYY-MM-DD).

    Args:
        value: Date string to parse
        field_name: Optional field name for context/logging

    Returns:
        ISO 8601 date string (YYYY-MM-DD) or None if unparseable
    """
    if not value or not isinstance(value, str):
        return None

    # Trim whitespace
    value = value.strip()

    if not value:
        return None

    # Fast path: already ISO 8601
    if ISO_DATE_PATTERN.match(value):
        return value

    # Try explicit formats first (faster than dateutil)
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.strftime('%Y-%m-%d')
        except ValueError:
            continue

    # Fallback: use dateutil for flexible parsing (handles many formats)
    # Use dayfirst=False for US format assumption (MM/DD/YYYY)
    try:
        parsed = dateutil_parser.parse(value, dayfirst=False)
        result = parsed.strftime('%Y-%m-%d')
        logger.debug(f"Parsed date using dateutil: '{value}' → '{result}' (field: {field_name})")
        return result
    except (ValueError, dateutil_parser.ParserError) as e:
        logger.debug(f"Failed to parse date '{value}' (field: {field_name}): {e}")
        return None


def is_valid_date_format(value: str) -> bool:
    """
    Check if value looks like a date (for type detection).

    Args:
        value: String to check

    Returns:
        True if value appears to be a date
    """
    if not value or not isinstance(value, str):
        return False

    value = value.strip()

    # Check against date-like pattern
    if ISO_DATE_PATTERN.match(value):
        return True

    # Check for common date separators and digit patterns
    date_indicators = ['-', '/', '.']
    has_separator = any(sep in value for sep in date_indicators)
    has_digits = any(c.isdigit() for c in value)

    # If it has both separators and digits, likely a date
    if has_separator and has_digits:
        # Quick check: does it have 4 consecutive digits (year)?
        if re.search(r'\d{4}', value):
            return True
        # Or at least 2 digits (day/month)?
        if re.search(r'\d{1,2}', value):
            return True

    # Check for month names
    month_names = ['jan', 'feb', 'mar', 'apr', 'may', 'jun',
                   'jul', 'aug', 'sep', 'oct', 'nov', 'dec',
                   'january', 'february', 'march', 'april', 'june',
                   'july', 'august', 'september', 'october', 'november', 'december']
    value_lower = value.lower()
    if any(month in value_lower for month in month_names):
        return True

    return False
