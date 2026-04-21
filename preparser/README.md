# PreParser

**Insurance File Preprocessor for LLM Consumption**

PreParser is a Python library that extracts and structures text content from various file formats (JSON, XML, HTML, PDF, Word, Excel, images) into a clean, readable format optimized for Large Language Model (LLM) processing.

## Features

### File Format Support
- **JSON** (.json) - Flattened to dotted notation (`patient.name: John`)
- **XML** (.xml) - Flattened element tree with attributes (`element.@attribute: value`)
- **HTML** (.html, .htm) - Structured text with headings, lists, tables
- **PDF** (.pdf) - Text + embedded image OCR with page markers
- **Word** (.docx) - Plain text extraction with heading detection
- **Excel** (.xlsx) - All sheets with headers and structured data
- **Images** (.png, .jpg, .jpeg, .tiff, .bmp) - OCR text extraction via Tesseract

### Core Features
- **Parallel Processing** (NEW in v0.2.0): Multi-process file processing for faster throughput
- **Text Cleanup** (NEW in v0.2.0): Conservative cleanup of OCR/PDF artifacts
- **PDF+OCR Hybrid** (NEW in v0.2.0): Extracts and OCRs embedded images in PDFs
- **Patient-specific output**: Creates subdirectories named after input folders
- **JSONL output**: One JSON object per file for easy LLM consumption
- **Optional .txt files**: Individual text files for debugging
- **Robust error handling**: Continues processing even if individual files fail
- **Progress tracking**: Real-time progress bar with tqdm
- **Extensible architecture**: Easy to add new file type handlers
- **Configurable**: PreParserConfig for fine-tuned control

## Installation

### Prerequisites

1. **Python 3.10+** required

2. **Tesseract OCR** (for image processing):
   - **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
   - **macOS**: `brew install tesseract`
   - **Linux**: `sudo apt-get install tesseract-ocr`

### Install Dependencies

```bash
pip install -r requirements.txt
```

## Quick Start

### Basic Usage (Sequential)

```python
from preparser import process_folder

# Process a patient folder (sequential, with text cleanup)
result = process_folder(
    input_dir=r"C:\path\to\patient\files",
    output_dir=r"C:\path\to\outputs"
)

print(f"Processed {result['successful']} files successfully")
print(f"Output: {result['output_path']}")
```

### Docling Processing (For Markdown Output)

```python
from preparser import process_folder, PreParserConfig

# Use Docling for document conversion to clean markdown
config = PreParserConfig.with_docling()

result = process_folder(
    input_dir=r"C:\path\to\patient\files",
    output_dir=r"C:\path\to\outputs",
    config=config
)

print(f"Processed {result['successful']} files to markdown")
```

### Parallel Processing (Recommended for Large Datasets)

```python
from preparser import process_folder, PreParserConfig

# Enable parallel processing with 4 workers
config = PreParserConfig.with_parallel(num_workers=4)

result = process_folder(
    input_dir=r"C:\path\to\patient\files",
    output_dir=r"C:\path\to\outputs",
    config=config
)

print(f"Processed {result['successful']} files in parallel")
```

### All Features Enabled

```python
from preparser import process_folder, PreParserConfig

# Enable all enhancements: parallel + cleanup + PDF OCR
config = PreParserConfig.with_all_features(num_workers=8)

result = process_folder(
    input_dir=r"C:\path\to\patient\files",
    output_dir=r"C:\path\to\outputs",
    config=config
)
```

## Usage

### Basic Usage (v0.2.0)

```python
from preparser import process_folder

result = process_folder(
    input_dir=r"C:\data\PATIENT_NAME_CARRIER_2025-01-01",
    output_dir=r"C:\outputs"
)

# Result structure:
# {
#     'total_files': 113,
#     'successful': 113,
#     'failed': 0,
#     'errors': [],
#     'output_path': 'C:\\outputs\\PATIENT_NAME_CARRIER_2025-01-01'
# }
```

### Advanced Configuration

```python
from preparser import (
    process_folder,
    PreParserConfig,
    ParallelConfig,
    CleanupConfig,
    PDFOCRConfig
)

# Custom configuration
config = PreParserConfig(
    # Parallel processing
    parallel=ParallelConfig(
        enabled=True,
        num_workers=4,
        use_processes=True  # Use ProcessPoolExecutor (CPU-bound)
    ),

    # Text cleanup
    cleanup=CleanupConfig(
        enabled=True,
        remove_null_bytes=True,
        normalize_whitespace=True
    ),

    # PDF+OCR settings
    pdf_ocr=PDFOCRConfig(
        extract_images=True,
        ocr_language='eng',
        min_image_size=100
    ),

    # Output settings
    write_jsonl=True,
    write_txt=True  # Also write individual .txt files
)

result = process_folder(
    input_dir=r"C:\data\patient_folder",
    output_dir=r"C:\outputs",
    config=config
)
```

### Custom Logging

```python
import logging

result = process_folder(
    input_dir=r"C:\data\patient_folder",
    output_dir=r"C:\outputs",
    log_level=logging.DEBUG,
    log_file="preparser.log"
)
```

## Output Structure

### Directory Structure

```
outputs/
└── PATIENT_NAME_CARRIER_2025-01-01/
    ├── results.jsonl          # Main output file
    └── txt_files/             # Optional individual text files
        ├── claim_001.json.txt
        ├── policy.html.txt
        └── report.pdf.txt
```

### JSONL Format

Each line in `results.jsonl` is a JSON object:

```json
{"filename": "claim_001.json", "type": "json", "text": "claim.id: 12345\nclaim.amount: 5000\nclaim.date: 2024-01-15", "file_size_mb": 0.02, "full_path": "C:\\data\\claim_001.json"}
{"filename": "policy.html", "type": "html", "text": "Title: Insurance Policy\n\n# Policy Agreement\n...", "file_size_mb": 0.15, "full_path": "C:\\data\\policy.html"}
{"filename": "report.pdf", "type": "pdf", "text": "--- Page 1 ---\n# Incident Report\nDate: 2024-03-10\n--- Page 2 ---\n...", "file_size_mb": 1.2, "full_path": "C:\\data\\report.pdf"}
```

## File Type Handlers

### JSON Handler

Flattens nested JSON structures into dotted notation for LLM readability:

**Input:**
```json
{
  "patient": {
    "name": "John Doe",
    "age": 30
  },
  "claims": [
    {"id": 1, "amount": 500},
    {"id": 2, "amount": 750}
  ]
}
```

**Output:**
```
patient.name: John Doe
patient.age: 30
claims[0].id: 1
claims[0].amount: 500
claims[1].id: 2
claims[1].amount: 750
```

### XML Handler (NEW in v0.2.0)

Flattens XML element tree into dotted notation with attribute support:

**Input:**
```xml
<root>
  <person id="123" status="active">
    <name>John Doe</name>
    <age>30</age>
  </person>
</root>
```

**Output:**
```
root.person.@id: 123
root.person.@status: active
root.person.name: John Doe
root.person.age: 30
```

- **Attributes**: Represented as `element.@attribute`
- **Namespaces**: Automatically removed for readability
- **Arrays**: Multiple elements with same tag use array notation `element[0]`, `element[1]`

### HTML Handler

Extracts structured content:
- Headings (h1-h6)
- Paragraphs
- Lists (ul, ol)
- Tables (markdown format)
- Meta tags and title
- Ignores: script, style, nav elements

### PDF Handler (Enhanced in v0.2.0)

- **Text extraction**: Regular PDF text with page markers (`--- Page N ---`)
- **Font-based heading detection**: Uses font size heuristics to identify headings
- **Table extraction**: Preserves table structure as markdown
- **Embedded image OCR** (NEW): Detects and OCRs images within PDFs
- **Multi-page support**: Handles documents of any length

**Output example with embedded images:**
```
--- Page 1 ---
# Document Title
Regular text content...

[Embedded Images]
Image 1: Text extracted from embedded image via OCR
Image 2: Another embedded image text

--- Page 2 ---
...
```

### Docling Processing (NEW in v0.2.1)

- **Advanced document conversion**: Uses Docling for high-quality markdown conversion
- **Complete documents**: Outputs entire documents without chunking to preserve structure
- **Table preservation**: Maintains table formatting and relationships
- **Multi-format support**: Handles PDFs, Word docs, and other office formats
- **Clean markdown output**: Professional-grade markdown with proper formatting

### Word Handler (NEW in v0.2.0)

Extracts plain text from Word documents (.docx):

- **Paragraphs**: Preserves document order
- **Headings**: Detected by style (Heading 1-6) and converted to markdown (`#`, `##`, etc.)
- **Tables**: Extracted as markdown-style tables
- **Does NOT preserve**: Formatting (bold, italic), images, headers/footers, comments

**Example output:**
```
# Document Title

This is a paragraph.

## Section Heading

More content here.

| Column 1 | Column 2 |
| --- | --- |
| Data 1 | Data 2 |
```

### Excel Handler (NEW in v0.2.0)

Extracts structured data from Excel spreadsheets (.xlsx):

- **All sheets**: Processes all worksheets by default
- **Sheet headers**: Each sheet marked with `--- Sheet: SheetName ---`
- **Column headers**: First row treated as headers
- **Empty cells**: Marked as `<empty>`
- **Formulas**: Evaluated to their values

**Example output:**
```
--- Sheet: Sheet1 ---
Name: John Doe
Age: 30
Email: john@example.com

Name: Jane Smith
Age: 25
Email: <empty>

--- Sheet: Sheet2 ---
...
```

### Image Handler (OCR)

- **Supported formats**: PNG, JPG, JPEG, TIFF, BMP
- **Language**: English (configurable)
- **Preprocessing**: Grayscale conversion and contrast enhancement for better accuracy
- **Requires**: Tesseract OCR installed on system

## Architecture

```
preparser/
├── __init__.py              # Public API (process_folder)
├── core.py                  # FileProcessor orchestrator
├── config.py                # NEW: Configuration management
├── cleanup.py               # NEW: Text cleanup utilities
├── parallel.py              # NEW: Parallel processing wrapper
├── models.py                # Data models (ProcessedFile, ProcessingResult)
├── writer.py                # JSONL and txt output writer
├── utils.py                 # File discovery, logging utilities
└── handlers/
    ├── base.py              # BaseHandler abstract class
    ├── json_handler.py      # JSON flattening handler
    ├── xml_handler.py       # NEW: XML flattening handler
    ├── html_handler.py      # BeautifulSoup HTML parser
    ├── pdf_handler.py       # Enhanced: PDF + embedded image OCR
    ├── word_handler.py      # NEW: Word document handler
    ├── excel_handler.py     # NEW: Excel spreadsheet handler
    └── image_handler.py     # pytesseract OCR handler
```

## What's New in v0.2.1

### Docling Processing Improvements
- **No chunking for Docling output**: Complete documents now written as single markdown files
- **Preserves table structure**: Tables no longer split across multiple files
- **Better semantic coherence**: Maintains document context and relationships
- **Improved for LLM consumption**: Complete documents provide better context for retrieval

### Why This Change?
Previous versions used Docling's HybridChunker which split documents into fragments that often broke:
- Table structures (headers separated from data)
- Related information across chunks
- Semantic coherence of sections

Insurance documents are typically small enough (1-3 pages) to fit in modern LLM context windows, so chunking is unnecessary and harmful. Complete documents preserve critical table relationships and context.

## What's New in v0.2.0

### 1. Parallel Processing
- **Multi-process execution** using `ProcessPoolExecutor` for CPU-bound tasks
- **Configurable worker count** (default: cpu_count() - 1)
- **Accurate progress tracking** with tqdm integration
- **Graceful error handling** - one file failure doesn't stop processing
- **Up to 4-5x faster** on multi-core systems with large datasets

### 2. Text Cleanup
- **Conservative artifact removal** to avoid data loss
- **Null byte removal** (\x00 characters)
- **Control character cleanup** (preserves newlines/tabs)
- **Whitespace normalization** (removes excessive spaces, trims lines)
- **Line break normalization** (CRLF → LF, max 2 consecutive blank lines)
- **Enabled by default**, configurable via `CleanupConfig`

### 3. PDF+OCR Hybrid Extraction
- **Embedded image detection** within PDF pages
- **Automatic OCR** on detected images using Tesseract
- **Merged output** - combines PDF text + image OCR into single field
- **Configurable** via `PDFOCRConfig` (min image size, language, logging)
- **Error resilient** - logs and skips failed images, continues processing

### 4. New File Format Support
- **Excel (.xlsx)**: All sheets with headers, empty cell markers
- **Word (.docx)**: Plain text with heading detection, table extraction
- **XML (.xml)**: Flattened element tree with attribute notation

### 5. Configuration Layer
- **PreParserConfig** for centralized configuration
- **Sub-configs**: ParallelConfig, CleanupConfig, PDFOCRConfig, ExcelConfig
- **Factory methods**: `with_parallel()`, `with_all_features()`
- **No parameter explosion** - clean, composable API

## Extending PreParser

### Adding a New File Type Handler

```python
from pathlib import Path
from preparser.handlers.base import BaseHandler

class ExcelHandler(BaseHandler):
    SUPPORTED_EXTENSIONS = {'.xlsx', '.xls'}

    def process(self, file_path: Path) -> str:
        self.validate_file(file_path)

        # Your extraction logic here
        import pandas as pd
        df = pd.read_excel(file_path)
        return df.to_string()

# Register the handler
from preparser.handlers import HANDLERS
HANDLERS['.xlsx'] = ExcelHandler()
HANDLERS['.xls'] = ExcelHandler()
```

## Error Handling

PreParser continues processing even when individual files fail:

```python
result = process_folder(input_dir="...", output_dir="...")

if result['errors']:
    print(f"Errors occurred in {len(result['errors'])} files:")
    for error in result['errors']:
        print(f"  - {error['file_path']}: {error['error_message']}")
```

## Performance

### Sequential Mode
- **Throughput**: ~4-5 files/second (varies by file type and size)
- **Memory efficient**: Uses generators for file discovery
- **Scalable**: Handles hundreds of files without issues

### Parallel Mode (NEW in v0.2.0)
- **Throughput**: ~15-20 files/second on 4-core systems (4-5x faster)
- **Worker default**: cpu_count() - 1
- **Scaling**: Linear performance improvement up to CPU core count
- **Best for**: Large datasets (100+ files), OCR-heavy workloads

### General
- **Warning threshold**: Logs warning for files > 50MB
- **Tested on**: 113 files processed in ~27 seconds (sequential), ~7 seconds (parallel, 8 workers)

## Limitations & Future Enhancements

### Current Limitations

1. **OCR Language**: English default (configurable via `PDFOCRConfig`)
2. **Excel Formats**: Only .xlsx supported (not .xls legacy format)
3. **Word Formats**: Only .docx supported (not .doc legacy format)
4. **PDF Image Extraction**: Uses page-to-image conversion (may miss some embedded images)

### Future Enhancements

- **Legacy Office Formats**: Support for .xls and .doc files
- **Additional Output Formats**: CSV, Parquet, database storage
- **Enhanced PDF Image Extraction**: Direct image stream extraction from PDF
- **Multi-language OCR**: Support for multiple Tesseract languages
- **Configuration Files**: YAML/TOML config for custom settings
- **Batch Processing API**: Process multiple folders in one call

## Troubleshooting

### Tesseract Not Found

**Error**: `TesseractNotFoundError`

**Solution**:
```python
# In preparser/handlers/image_handler.py, uncomment and set:
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### PDF Font Warnings

**Message**: `Could not get FontBBox from font descriptor`

**Impact**: Informational only - does not prevent text extraction. These warnings occur with certain PDF fonts but don't affect output quality.

### Import Errors

Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Examples

See `examples/basic_usage.py` for complete working examples.

## License

MIT License

## Contributing

Contributions welcome! To add a new file type:

1. Create a handler in `preparser/handlers/`
2. Inherit from `BaseHandler`
3. Implement `process(self, file_path: Path) -> str`
4. Register in `preparser/handlers/__init__.py`

## Support

For issues, questions, or feature requests, please open an issue on GitHub.

---

**Built for**: Processing insurance provider files for LLM-based data extraction and analysis.
