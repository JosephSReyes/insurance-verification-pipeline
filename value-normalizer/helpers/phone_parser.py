"""
Phone number parsing and normalization.

Input formats:
- (555) 123-4567
- 555-123-4567
- 5551234567
- +1-555-123-4567
- 1.555.123.4567

Output: Standardized format (digits only, preserve extensions)
"""
import re
import logging
from typing import Optional


logger = logging.getLogger('value_normalizer')

# Pattern to extract digits from phone numbers
DIGITS_ONLY = re.compile(r'\D')

# Extension patterns
EXTENSION_PATTERN = re.compile(r'\b(ext|extension|x)\s*\.?\s*(\d+)', re.IGNORECASE)


def parse_phone(value: str) -> Optional[str]:
    """
    Parse and normalize phone number.

    Removes all formatting characters, validates length,
    handles country codes and extensions.

    Args:
        value: Phone number string to parse

    Returns:
        Normalized phone number string (digits only) or None if invalid
    """
    if not value or not isinstance(value, str):
        return None

    value = value.strip()

    if not value:
        return None

    # Check for extension
    extension = None
    ext_match = EXTENSION_PATTERN.search(value)
    if ext_match:
        extension = ext_match.group(2)
        # Remove extension from value for main number processing
        value = value[:ext_match.start()].strip()

    # Strip all non-digit characters
    digits = DIGITS_ONLY.sub('', value)

    if not digits:
        return None

    # Handle country code (assume US/Canada +1 if 11 digits starting with 1)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]  # Remove leading 1

    # Validate length (US/Canada phone numbers are 10 digits)
    if len(digits) == 10:
        result = digits
        if extension:
            result += f" ext. {extension}"
        return result
    elif len(digits) == 7:
        # Local number without area code - keep as-is
        return digits
    else:
        # Invalid length - return cleaned digits anyway
        logger.debug(f"Phone number has unusual length ({len(digits)} digits): {value}")
        result = digits
        if extension:
            result += f" ext. {extension}"
        return result


def is_valid_phone_format(value: str) -> bool:
    """
    Check if value looks like a phone number (for type detection).

    Args:
        value: String to check

    Returns:
        True if value appears to be a phone number
    """
    if not value or not isinstance(value, str):
        return False

    value = value.strip()

    # Check for phone number indicators
    phone_chars = re.compile(r'[\d\s\-\.\(\)\+]')
    if not phone_chars.match(value):
        return False

    # Extract digits
    digits = DIGITS_ONLY.sub('', value)

    # Phone numbers typically have 7-15 digits
    if 7 <= len(digits) <= 15:
        # Check for common phone formatting patterns
        if any(char in value for char in ['(', ')', '-', '.']):
            return True
        # Or if it's a long string of digits
        if len(digits) >= 10:
            return True

    return False
