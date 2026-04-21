"""XML file handler with element tree flattening."""

from pathlib import Path
from typing import Any, Dict, List
import xml.etree.ElementTree as ET

from .base import BaseHandler


class XMLHandler(BaseHandler):
    """
    Handler for XML files.

    Flattens XML element tree into dotted notation similar to JSON handler.
    Attributes are represented as element.@attribute notation.

    Example:
        Input:
            <root>
                <person id="123" status="active">
                    <name>John Doe</name>
                    <age>30</age>
                </person>
            </root>

        Output:
            root.person.@id: 123
            root.person.@status: active
            root.person.name: John Doe
            root.person.age: 30
    """

    SUPPORTED_EXTENSIONS = {'.xml'}

    def process(self, file_path: Path) -> str:
        """
        Process XML file and flatten to dotted notation.

        Args:
            file_path: Path to XML file

        Returns:
            Flattened XML as text

        Raises:
            xml.etree.ElementTree.ParseError: If file is not valid XML
        """
        self.validate_file(file_path)

        tree = ET.parse(file_path)
        root = tree.getroot()

        flattened = self._flatten_element(root)
        return self._format_output(flattened)

    def _flatten_element(
        self,
        element: ET.Element,
        parent_key: str = '',
        separator: str = '.'
    ) -> Dict[str, Any]:
        """
        Recursively flatten XML element tree.

        Args:
            element: XML Element to flatten
            parent_key: Parent key for nesting
            separator: Separator for nested keys (default: '.')

        Returns:
            Flattened dictionary with dotted keys
        """
        items: List[tuple] = []

        # Build current key
        tag = self._clean_tag(element.tag)
        current_key = f"{parent_key}{separator}{tag}" if parent_key else tag

        # Add attributes as @attribute notation
        if element.attrib:
            for attr_name, attr_value in element.attrib.items():
                attr_key = f"{current_key}.@{attr_name}"
                items.append((attr_key, attr_value))

        # Handle element text content
        if element.text and element.text.strip():
            items.append((current_key, element.text.strip()))

        # Group children by tag to handle multiple elements with same tag
        children_by_tag: Dict[str, List[ET.Element]] = {}
        for child in element:
            child_tag = self._clean_tag(child.tag)
            if child_tag not in children_by_tag:
                children_by_tag[child_tag] = []
            children_by_tag[child_tag].append(child)

        # Process children
        for child_tag, children in children_by_tag.items():
            if len(children) == 1:
                # Single child - no array notation needed
                child_items = self._flatten_element(children[0], current_key, separator)
                items.extend(child_items.items())
            else:
                # Multiple children with same tag - use array notation
                for index, child in enumerate(children):
                    child_key = f"{current_key}.{child_tag}[{index}]"
                    child_items = self._flatten_element(child, child_key, separator='')
                    items.extend(child_items.items())

        return dict(items)

    def _clean_tag(self, tag: str) -> str:
        """
        Clean XML tag by removing namespace.

        Args:
            tag: XML tag (may include namespace)

        Returns:
            Cleaned tag without namespace
        """
        # Remove namespace (e.g., {http://example.com}tag → tag)
        if '}' in tag:
            return tag.split('}', 1)[1]
        return tag

    def _format_output(self, flattened: Dict[str, Any]) -> str:
        """
        Format flattened dictionary as text output.

        Args:
            flattened: Flattened dictionary

        Returns:
            Formatted string with key-value pairs
        """
        lines = []
        for key, value in flattened.items():
            if value is None:
                lines.append(f"{key}: null")
            elif value == "":
                lines.append(f"{key}: ")
            else:
                # Convert value to string and handle multiline
                value_str = str(value).strip()
                if '\n' in value_str:
                    # For multiline values, indent continuation lines
                    value_lines = value_str.split('\n')
                    lines.append(f"{key}: {value_lines[0]}")
                    for line in value_lines[1:]:
                        lines.append(f"  {line}")
                else:
                    lines.append(f"{key}: {value_str}")

        return '\n'.join(lines)
