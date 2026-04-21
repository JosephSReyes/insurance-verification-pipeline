"""
Parsing strategies for extracting fields from text.
"""
import re
from typing import Dict, Optional, Tuple


class KeyValueParser:
    """
    Parses key-value pairs from structured text.

    Format: "key: value" on each line
    Example: "firstName: ALEX"
    """

    CONFIDENCE = 0.95

    @staticmethod
    def parse(text: str) -> Tuple[Dict[str, str], float]:
        """
        Parse key-value pairs from text.

        Args:
            text: Input text with key-value pairs

        Returns:
            Tuple of (parsed fields dict, confidence score)
        """
        fields = {}
        lines = text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Match "key: value" pattern
            match = re.match(r'^([^:]+):\s*(.*)$', line)
            if match:
                key = match.group(1).strip()
                value = match.group(2).strip()

                # Skip empty values or "None"
                if value and value != 'None':
                    fields[key] = value

        # Return confidence based on whether we found any fields
        confidence = KeyValueParser.CONFIDENCE if fields else 0.0
        return fields, confidence


class PatternParser:
    """
    Parses fields using pattern matching for less structured text.

    Uses regex patterns to extract common insurance-related fields.
    """

    CONFIDENCE = 0.80

    # Common patterns for insurance fields
    PATTERNS = {
        'date_of_birth': [
            r'(?:DOB|date of birth|birth date)[:\s]+(\d{4}-\d{2}-\d{2})',
            r'(?:DOB|date of birth|birth date)[:\s]+(\d{2}/\d{2}/\d{4})',
        ],
        'member_id': [
            r'(?:member|subscriber|patient)\s+(?:id|number)[:\s]+([A-Z0-9-]+)',
        ],
        'group_number': [
            r'group\s+(?:number|#)[:\s]+([A-Z0-9-]+)',
        ],
        'plan_name': [
            r'plan\s+name[:\s]+([^\n]+)',
        ],
    }

    @staticmethod
    def parse(text: str) -> Tuple[Dict[str, str], float]:
        """
        Parse fields using pattern matching.

        Args:
            text: Input text to parse

        Returns:
            Tuple of (parsed fields dict, confidence score)
        """
        fields = {}

        for field_name, patterns in PatternParser.PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    fields[field_name] = match.group(1).strip()
                    break  # Stop at first match for this field

        # Return confidence based on whether we found any fields
        confidence = PatternParser.CONFIDENCE if fields else 0.0
        return fields, confidence


class HybridParser:
    """
    Combines key-value and pattern parsing strategies.

    Tries key-value parsing first (higher confidence), falls back to pattern
    parsing if key-value parsing yields no results.
    """

    FALLBACK_CONFIDENCE = 0.60

    @staticmethod
    def parse(text: str) -> Tuple[Dict[str, str], float]:
        """
        Parse text using hybrid approach.

        Args:
            text: Input text to parse

        Returns:
            Tuple of (parsed fields dict, confidence score)
        """
        # Try key-value parsing first
        kv_fields, kv_confidence = KeyValueParser.parse(text)

        if kv_fields:
            return kv_fields, kv_confidence

        # Fall back to pattern parsing
        pattern_fields, pattern_confidence = PatternParser.parse(text)

        if pattern_fields:
            return pattern_fields, pattern_confidence

        # No fields extracted - return empty with zero confidence
        return {}, 0.0
