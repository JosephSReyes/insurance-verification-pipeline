"""Conservative text cleanup utilities for extracted content."""

import re
from typing import Optional

from .config import CleanupConfig


class TextCleaner:
    """
    Conservative text cleanup for OCR and PDF artifacts.

    This class applies minimal, safe transformations to remove common
    artifacts without risking data loss. It avoids aggressive cleaning
    that could remove valid content.

    Key principle: When in doubt, preserve the text.
    """

    def __init__(self, config: Optional[CleanupConfig] = None):
        """
        Initialize text cleaner.

        Args:
            config: CleanupConfig object (default: all cleanup enabled)
        """
        self.config = config or CleanupConfig()

    def clean(self, text: str) -> str:
        """
        Apply conservative text cleanup.

        Args:
            text: Raw extracted text

        Returns:
            Cleaned text with artifacts removed
        """
        if not self.config.enabled or not text:
            return text

        cleaned = text

        # Remove null bytes (always unsafe in text)
        if self.config.remove_null_bytes:
            cleaned = self._remove_null_bytes(cleaned)

        # Remove non-printable control characters
        if self.config.remove_control_chars:
            cleaned = self._remove_control_chars(cleaned)

        # Normalize whitespace
        if self.config.normalize_whitespace:
            cleaned = self._normalize_whitespace(cleaned)

        # Normalize line breaks
        if self.config.normalize_line_breaks:
            cleaned = self._normalize_line_breaks(cleaned)

        return cleaned

    def _remove_null_bytes(self, text: str) -> str:
        """
        Remove null bytes from text.

        Null bytes (\x00) are never valid in UTF-8 text and can cause
        issues with downstream processing.

        Args:
            text: Input text

        Returns:
            Text with null bytes removed
        """
        return text.replace('\x00', '')

    def _remove_control_chars(self, text: str) -> str:
        """
        Remove non-printable control characters.

        Preserves:
        - Newlines (\n, \r)
        - Tabs (\t)
        - Standard printable characters

        Removes:
        - Other ASCII control characters (0x00-0x1F, 0x7F-0x9F)
        - Excludes common whitespace (newline, tab, carriage return)

        Args:
            text: Input text

        Returns:
            Text with control characters removed
        """
        # Remove control chars except newline, carriage return, and tab
        # Pattern: Match control characters (0x00-0x1F and 0x7F-0x9F)
        # except \n (0x0A), \r (0x0D), \t (0x09)
        return re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', text)

    def _normalize_whitespace(self, text: str) -> str:
        """
        Normalize excessive whitespace.

        Transformations:
        - Multiple spaces → single space
        - Space at start/end of lines → removed
        - Does NOT collapse newlines (preserves document structure)

        Args:
            text: Input text

        Returns:
            Text with normalized whitespace
        """
        # Replace multiple spaces with single space (but not newlines)
        # This preserves paragraph breaks while cleaning up spacing
        lines = text.split('\n')
        normalized_lines = []

        for line in lines:
            # Collapse multiple spaces within a line
            normalized_line = re.sub(r' {2,}', ' ', line)
            # Strip leading/trailing whitespace from each line
            normalized_line = normalized_line.strip()
            normalized_lines.append(normalized_line)

        return '\n'.join(normalized_lines)

    def _normalize_line_breaks(self, text: str) -> str:
        """
        Normalize line break styles.

        Transformations:
        - Windows (CRLF: \r\n) → Unix (LF: \n)
        - Old Mac (CR: \r) → Unix (LF: \n)
        - Remove excessive consecutive blank lines (3+ → 2)

        Args:
            text: Input text

        Returns:
            Text with normalized line breaks
        """
        # Normalize different line break styles to \n
        normalized = text.replace('\r\n', '\n')  # Windows → Unix
        normalized = normalized.replace('\r', '\n')  # Old Mac → Unix

        # Reduce excessive blank lines (3+ consecutive → 2)
        # This preserves intentional section breaks while removing artifacts
        normalized = re.sub(r'\n{3,}', '\n\n', normalized)

        return normalized

    @staticmethod
    def is_likely_artifact(text: str, min_length: int = 10) -> bool:
        """
        Heuristic to detect if text is likely an OCR/PDF artifact.

        This is conservative - only flags obvious artifacts to avoid
        false positives that could lose valid data.

        Artifact indicators:
        - Very short text (< min_length characters)
        - Mostly non-alphanumeric characters
        - Excessive special characters

        Args:
            text: Text to check
            min_length: Minimum length for valid text (default: 10)

        Returns:
            True if text is likely an artifact, False otherwise
        """
        if not text or len(text.strip()) < min_length:
            return True

        # Count alphanumeric vs total characters
        alphanumeric = sum(c.isalnum() for c in text)
        total = len(text.strip())

        if total == 0:
            return True

        # If less than 20% alphanumeric, likely artifact
        alphanumeric_ratio = alphanumeric / total
        if alphanumeric_ratio < 0.2:
            return True

        return False


def clean_text(text: str, config: Optional[CleanupConfig] = None) -> str:
    """
    Convenience function for text cleanup.

    Args:
        text: Raw extracted text
        config: CleanupConfig object (default: all cleanup enabled)

    Returns:
        Cleaned text

    Example:
        >>> clean_text("Hello  world\r\n\r\nTest\x00")
        'Hello world\\n\\nTest'
    """
    cleaner = TextCleaner(config)
    return cleaner.clean(text)
