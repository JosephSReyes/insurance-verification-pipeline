"""
Custom JSON to Markdown converter.

Converts any JSON structure to human-readable Markdown format without
requiring prior knowledge of the schema.
"""

from typing import Any, List, Dict


class JSONToMarkdownConverter:
    """
    Converts arbitrary JSON structures to formatted Markdown.

    Handles:
    - Objects: Converted to key-value lists with headers
    - Arrays of objects: Converted to Markdown tables
    - Arrays of primitives: Converted to bulleted lists
    - Nested structures: Properly indented with headers
    """

    def __init__(self):
        self.indent_level = 0

    def convert(self, data: Any, title: str = None) -> str:
        """
        Convert JSON data to Markdown format.

        Args:
            data: JSON data (dict, list, or primitive)
            title: Optional title for the document

        Returns:
            Formatted Markdown string
        """
        lines = []

        if title:
            lines.append(f"# {title}\n")

        lines.extend(self._convert_value(data))

        return '\n'.join(lines)

    def _convert_value(self, value: Any, key: str = None, level: int = 0) -> List[str]:
        """
        Recursively convert a value to Markdown lines.

        Args:
            value: Value to convert
            key: Optional key name for this value
            level: Current nesting level

        Returns:
            List of Markdown lines
        """
        lines = []

        if value is None:
            if key:
                lines.append(f"**{key}:** `null`")
            else:
                lines.append("`null`")

        elif isinstance(value, bool):
            bool_str = "true" if value else "false"
            if key:
                lines.append(f"**{key}:** `{bool_str}`")
            else:
                lines.append(f"`{bool_str}`")

        elif isinstance(value, (int, float)):
            if key:
                lines.append(f"**{key}:** `{value}`")
            else:
                lines.append(f"`{value}`")

        elif isinstance(value, str):
            if key:
                lines.append(f"**{key}:** {value}")
            else:
                lines.append(value)

        elif isinstance(value, dict):
            lines.extend(self._convert_object(value, key, level))

        elif isinstance(value, list):
            lines.extend(self._convert_array(value, key, level))

        return lines

    def _convert_object(self, obj: Dict, key: str = None, level: int = 0) -> List[str]:
        """
        Convert a dictionary/object to Markdown.

        Args:
            obj: Dictionary to convert
            key: Optional key name for this object
            level: Current nesting level

        Returns:
            List of Markdown lines
        """
        lines = []

        # Add header for this object if it has a key
        if key:
            header_level = min(level + 2, 6)  # Max heading level is 6
            lines.append(f"{'#' * header_level} {key}\n")

        # Convert each key-value pair
        for k, v in obj.items():
            if isinstance(v, dict):
                lines.extend(self._convert_value(v, k, level + 1))
            elif isinstance(v, list):
                lines.extend(self._convert_value(v, k, level + 1))
            else:
                lines.extend(self._convert_value(v, k, level + 1))

        lines.append("")  # Add blank line after object

        return lines

    def _convert_array(self, arr: List, key: str = None, level: int = 0) -> List[str]:
        """
        Convert an array to Markdown (table or list).

        Args:
            arr: Array to convert
            key: Optional key name for this array
            level: Current nesting level

        Returns:
            List of Markdown lines
        """
        lines = []

        if not arr:
            if key:
                lines.append(f"**{key}:** `[]` (empty)")
            return lines

        # Add header for this array if it has a key
        if key:
            header_level = min(level + 2, 6)
            lines.append(f"{'#' * header_level} {key}\n")

        # Check if all items are objects with same keys (table candidate)
        if all(isinstance(item, dict) for item in arr):
            # Check if objects have consistent keys
            if arr and len(arr) > 0:
                all_keys = set()
                for item in arr:
                    all_keys.update(item.keys())

                # Check if any values are complex (nested objects/arrays)
                has_complex = self._has_complex_values(arr)

                # If has complex nested data, use numbered list to show everything
                if has_complex:
                    for idx, item in enumerate(arr, 1):
                        item_header = f"{'#' * min(level + 3, 6)} Item {idx}\n"
                        lines.append(item_header)
                        lines.extend(self._convert_object(item, None, level + 2))
                # If simple structure and reasonable columns, create a table
                elif len(all_keys) > 0 and len(all_keys) <= 10:
                    lines.extend(self._create_table(arr, list(all_keys)))
                else:
                    # Too many columns, use numbered list
                    for idx, item in enumerate(arr, 1):
                        item_header = f"{'#' * min(level + 3, 6)} Item {idx}\n"
                        lines.append(item_header)
                        lines.extend(self._convert_object(item, None, level + 2))

        # Array of primitives - use bulleted list
        elif all(isinstance(item, (str, int, float, bool, type(None))) for item in arr):
            for item in arr:
                item_str = self._format_primitive(item)
                lines.append(f"- {item_str}")
            lines.append("")

        # Mixed array - numbered list
        else:
            for idx, item in enumerate(arr, 1):
                lines.append(f"{idx}. {self._format_any(item, level + 1)}")
            lines.append("")

        return lines

    def _has_complex_values(self, objects: List[Dict]) -> bool:
        """
        Check if any object in the list has complex (nested) values.

        Args:
            objects: List of dictionaries to check

        Returns:
            True if any value is a dict or list
        """
        for obj in objects:
            for value in obj.values():
                if isinstance(value, (dict, list)):
                    return True
        return False

    def _create_table(self, objects: List[Dict], keys: List[str]) -> List[str]:
        """
        Create a Markdown table from a list of objects.

        Args:
            objects: List of dictionaries
            keys: Column keys

        Returns:
            List of Markdown table lines
        """
        lines = []

        # Header row
        header = "| " + " | ".join(keys) + " |"
        lines.append(header)

        # Separator row
        separator = "| " + " | ".join(["---"] * len(keys)) + " |"
        lines.append(separator)

        # Data rows
        for obj in objects:
            row_values = []
            for key in keys:
                value = obj.get(key)
                row_values.append(self._format_table_cell(value))
            row = "| " + " | ".join(row_values) + " |"
            lines.append(row)

        lines.append("")  # Blank line after table

        return lines

    def _format_table_cell(self, value: Any) -> str:
        """
        Format a value for display in a table cell.

        Args:
            value: Value to format

        Returns:
            Formatted string
        """
        if value is None:
            return "`null`"
        elif isinstance(value, bool):
            return "`true`" if value else "`false`"
        elif isinstance(value, (int, float)):
            return f"`{value}`"
        elif isinstance(value, str):
            # Escape pipe characters and limit length
            escaped = value.replace("|", "\\|").replace("\n", " ")
            if len(escaped) > 50:
                return escaped[:47] + "..."
            return escaped
        elif isinstance(value, (dict, list)):
            return "`[complex]`"
        else:
            return str(value)

    def _format_primitive(self, value: Any) -> str:
        """
        Format a primitive value for display.

        Args:
            value: Primitive value

        Returns:
            Formatted string
        """
        if value is None:
            return "`null`"
        elif isinstance(value, bool):
            return "`true`" if value else "`false`"
        elif isinstance(value, (int, float)):
            return f"`{value}`"
        else:
            return str(value)

    def _format_any(self, value: Any, level: int = 0) -> str:
        """
        Format any value as a string.

        Args:
            value: Value to format
            level: Current nesting level

        Returns:
            Formatted string
        """
        if isinstance(value, dict):
            return f"Object with {len(value)} properties"
        elif isinstance(value, list):
            return f"Array with {len(value)} items"
        else:
            return self._format_primitive(value)
