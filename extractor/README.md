# Extractor

A Python tool for extracting structured field/value pairs from dental insurance verification data processed by PreParser.

## Overview

The Extractor processes JSONL output from the PreParser stage and converts raw text data into structured field/value pairs for downstream normalization stages.

## Features

- **Hybrid Parsing**: Uses key-value parsing with pattern matching fallback
- **Dynamic Field Extraction**: Automatically extracts all fields and maps them to semantic names
- **Confidence Scoring**: Assigns confidence scores based on parsing method success
- **Batch Processing**: Process single patients or entire directories
- **Provider-Agnostic**: No hardcoded insurance provider rules
- **Modular Design**: Easy to extend with LLM-based extraction in the future

## Installation

No dependencies required - uses Python standard library only.

Requirements:
- Python 3.10+

## Usage

### Process a Single Patient

```bash
python main.py --patient-folder "C:\Path\To\Patient\Folder"
```

### Process All Patients (Batch Mode)

```bash
python main.py --preparser-dir "C:\Path\To\PreParser\outputs"
```

### Specify Custom Output Directory

```bash
python main.py --preparser-dir "C:\Path\To\PreParser\outputs" --output-dir "C:\Custom\Output"
```

### Enable Verbose Logging

```bash
python main.py --patient-folder "C:\Path\To\Patient" --verbose
```

## Input Format

The Extractor expects PreParser output in this format:

```
PreParser/outputs/
└── PATIENT_FOLDER_NAME/
    └── results.jsonl
```

Each line in `results.jsonl` contains:
```json
{
  "filename": "planSummary.json",
  "type": "json",
  "text": "firstName: ALEX\nlastName: THOMPSON\n...",
  "file_size_mb": 0.0,
  "full_path": "C:\\..."
}
```

## Output Format

The Extractor produces `extractor_results.jsonl` for each patient:

```
Extractor/outputs/
└── PATIENT_FOLDER_NAME/
    └── extractor_results.jsonl
```

Each line contains a semantic meaning chunk:
```json
{
  "field": "patient_first_name",
  "value": "ALEX",
  "source_file": "planSummary.json",
  "source_line": 1,
  "confidence": 0.95
}
```

## Architecture

```
extractor/
├── main.py           # CLI entry point
├── extractor.py      # Core extraction logic
├── parsers.py        # Parsing strategies (key-value, pattern matching)
├── field_mapper.py   # Maps raw keys to semantic field names
└── utils.py          # File I/O and logging utilities
```

### Components

**HybridParser** (`parsers.py`):
- Tries key-value parsing first (confidence: 0.95)
- Falls back to pattern matching (confidence: 0.80)
- Returns low confidence (0.60) if both fail

**FieldMapper** (`field_mapper.py`):
- Maps raw keys to standardized semantic names
- Handles camelCase to snake_case conversion
- Adds category prefixes (patient_, plan_, benefit_, etc.)

**Extractor** (`extractor.py`):
- Coordinates the extraction pipeline
- Processes JSONL files line by line
- Generates field/value records for output

## Example

```bash
# Process a patient folder
python main.py --patient-folder "C:\path\to\preparser\outputs\JANE_DOE_TESTINS_FB_2025-01-15_09-30-00"

# Output:
# 2025-01-15 09:30:26 - extractor - INFO - Processing patient: JANE_DOE_TESTINS_FB_2025-01-15_09-30-00
# 2025-01-15 09:30:27 - extractor - INFO - Extracted 1686 fields -> outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/extractor_results.jsonl
```

## Future Extensions

The modular design allows for easy extensions:

1. **LLM Integration**: Add LLM-based extraction for complex fields
2. **Provider-Specific Rules**: Add extraction rules for specific insurance providers
3. **Validation**: Add field validation and normalization
4. **Conflict Resolution**: Handle duplicate/conflicting field values

## License

Internal use only.
