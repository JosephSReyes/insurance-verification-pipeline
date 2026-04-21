"""Unit tests for PreParser enhancements (v0.2.0)."""

import pytest
from pathlib import Path
import tempfile
import shutil

from preparser.config import PreParserConfig, ParallelConfig, CleanupConfig
from preparser.cleanup import TextCleaner, clean_text
from preparser.handlers.excel_handler import ExcelHandler
from preparser.handlers.word_handler import WordHandler
from preparser.handlers.xml_handler import XMLHandler


class TestCleanupConfig:
    """Test CleanupConfig configuration."""

    def test_default_config(self):
        """Test default cleanup configuration."""
        config = CleanupConfig()
        assert config.enabled is True
        assert config.remove_null_bytes is True
        assert config.remove_control_chars is True
        assert config.normalize_whitespace is True
        assert config.normalize_line_breaks is True


class TestTextCleaner:
    """Test TextCleaner functionality."""

    def test_remove_null_bytes(self):
        """Test null byte removal."""
        cleaner = TextCleaner()
        text = "Hello\x00World"
        result = cleaner.clean(text)
        assert "\x00" not in result
        assert result == "HelloWorld"

    def test_remove_control_chars(self):
        """Test control character removal."""
        cleaner = TextCleaner()
        # Include some control chars but preserve newlines and tabs
        text = "Hello\x01\x02World\nNew\tLine"
        result = cleaner.clean(text)
        assert "\x01" not in result
        assert "\x02" not in result
        assert "\n" in result  # Preserve newlines
        assert "\t" in result  # Preserve tabs

    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        cleaner = TextCleaner()
        text = "Hello    World\n  Multiple   Spaces  "
        result = cleaner.clean(text)
        assert "Hello World" in result
        assert "    " not in result

    def test_normalize_line_breaks(self):
        """Test line break normalization."""
        cleaner = TextCleaner()
        # Windows CRLF
        text = "Line1\r\nLine2\r\n\r\nLine3\n\n\n\nLine4"
        result = cleaner.clean(text)
        assert "\r" not in result
        # Max 2 consecutive newlines
        assert "\n\n\n" not in result

    def test_disabled_cleanup(self):
        """Test cleanup when disabled."""
        config = CleanupConfig(enabled=False)
        cleaner = TextCleaner(config)
        text = "Hello\x00  World  \r\n"
        result = cleaner.clean(text)
        # Should return unchanged
        assert result == text

    def test_is_likely_artifact(self):
        """Test artifact detection heuristic."""
        # Short text
        assert TextCleaner.is_likely_artifact("abc") is True

        # Mostly special characters
        assert TextCleaner.is_likely_artifact("!!!@@@###$$$") is True

        # Valid text
        assert TextCleaner.is_likely_artifact("This is valid text content") is False


class TestParallelConfig:
    """Test ParallelConfig configuration."""

    def test_default_config(self):
        """Test default parallel configuration."""
        config = ParallelConfig()
        assert config.enabled is False
        assert config.num_workers is None
        assert config.use_processes is True

    def test_get_num_workers_default(self):
        """Test default worker count."""
        config = ParallelConfig()
        workers = config.get_num_workers()
        # Should be cpu_count() - 1, minimum 1
        assert workers >= 1

    def test_get_num_workers_custom(self):
        """Test custom worker count."""
        config = ParallelConfig(num_workers=4)
        assert config.get_num_workers() == 4

    def test_get_num_workers_minimum(self):
        """Test minimum worker count of 1."""
        config = ParallelConfig(num_workers=0)
        assert config.get_num_workers() == 1


class TestPreParserConfig:
    """Test PreParserConfig configuration."""

    def test_default_config(self):
        """Test default PreParser configuration."""
        config = PreParserConfig.default()
        assert config.parallel.enabled is False
        assert config.cleanup.enabled is True
        assert config.write_jsonl is True
        assert config.write_txt is False

    def test_with_parallel(self):
        """Test parallel configuration factory."""
        config = PreParserConfig.with_parallel(num_workers=4)
        assert config.parallel.enabled is True
        assert config.parallel.num_workers == 4

    def test_with_all_features(self):
        """Test all-features configuration factory."""
        config = PreParserConfig.with_all_features(num_workers=8)
        assert config.parallel.enabled is True
        assert config.parallel.num_workers == 8
        assert config.cleanup.enabled is True
        assert config.pdf_ocr.extract_images is True
        assert config.excel.extract_all_sheets is True


class TestExcelHandler:
    """Test Excel file handler."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp = tempfile.mkdtemp()
        yield Path(temp)
        shutil.rmtree(temp)

    def test_handler_extensions(self):
        """Test supported extensions."""
        handler = ExcelHandler()
        assert '.xlsx' in handler.SUPPORTED_EXTENSIONS

    def test_can_handle(self):
        """Test file extension matching."""
        handler = ExcelHandler()
        assert handler.can_handle(Path("test.xlsx")) is True
        assert handler.can_handle(Path("test.xls")) is False
        assert handler.can_handle(Path("test.pdf")) is False


class TestWordHandler:
    """Test Word document handler."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp = tempfile.mkdtemp()
        yield Path(temp)
        shutil.rmtree(temp)

    def test_handler_extensions(self):
        """Test supported extensions."""
        handler = WordHandler()
        assert '.docx' in handler.SUPPORTED_EXTENSIONS

    def test_can_handle(self):
        """Test file extension matching."""
        handler = WordHandler()
        assert handler.can_handle(Path("test.docx")) is True
        assert handler.can_handle(Path("test.doc")) is False
        assert handler.can_handle(Path("test.pdf")) is False


class TestXMLHandler:
    """Test XML file handler."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp = tempfile.mkdtemp()
        yield Path(temp)
        shutil.rmtree(temp)

    def test_handler_extensions(self):
        """Test supported extensions."""
        handler = XMLHandler()
        assert '.xml' in handler.SUPPORTED_EXTENSIONS

    def test_can_handle(self):
        """Test file extension matching."""
        handler = XMLHandler()
        assert handler.can_handle(Path("test.xml")) is True
        assert handler.can_handle(Path("test.json")) is False

    def test_process_simple_xml(self, temp_dir):
        """Test processing simple XML file."""
        handler = XMLHandler()

        # Create test XML file
        xml_content = '''<?xml version="1.0"?>
<root>
    <person id="123">
        <name>John Doe</name>
        <age>30</age>
    </person>
</root>'''

        xml_file = temp_dir / "test.xml"
        xml_file.write_text(xml_content, encoding='utf-8')

        # Process file
        result = handler.process(xml_file)

        # Verify output
        assert "root.person.@id: 123" in result
        assert "root.person.name: John Doe" in result
        assert "root.person.age: 30" in result

    def test_process_xml_with_arrays(self, temp_dir):
        """Test processing XML with multiple elements of same tag."""
        handler = XMLHandler()

        xml_content = '''<?xml version="1.0"?>
<root>
    <item>First</item>
    <item>Second</item>
    <item>Third</item>
</root>'''

        xml_file = temp_dir / "test.xml"
        xml_file.write_text(xml_content, encoding='utf-8')

        result = handler.process(xml_file)

        # Verify array notation
        assert "root.item[0]: First" in result
        assert "root.item[1]: Second" in result
        assert "root.item[2]: Third" in result

    def test_clean_tag_with_namespace(self):
        """Test namespace removal from tags."""
        handler = XMLHandler()

        tag = "{http://example.com/ns}element"
        cleaned = handler._clean_tag(tag)

        assert cleaned == "element"
        assert "{" not in cleaned


class TestIntegration:
    """Integration tests for new features."""

    def test_config_integration(self):
        """Test configuration integration with process_folder API."""
        from preparser import PreParserConfig

        # Create config with all features
        config = PreParserConfig.with_all_features(num_workers=4)

        # Verify all settings
        assert config.parallel.enabled is True
        assert config.parallel.num_workers == 4
        assert config.cleanup.enabled is True
        assert config.pdf_ocr.extract_images is True

    def test_cleanup_integration(self):
        """Test cleanup integration with text processing."""
        from preparser.cleanup import clean_text
        from preparser.config import CleanupConfig

        # Test text with artifacts
        text = "Hello\x00  World  \r\n\r\nTest\n\n\n\nContent"

        config = CleanupConfig(enabled=True)
        result = clean_text(text, config)

        # Verify cleanup
        assert "\x00" not in result
        assert "\r" not in result
        assert "\n\n\n" not in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
