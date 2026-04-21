# ValueNormalizer

Normalizes extracted field values from FieldNormalizer output.

## Purpose

ValueNormalizer is the second stage in the data normalization pipeline. While FieldNormalizer standardizes field names syntactically, ValueNormalizer normalizes the actual **values** based on their content and field type.

**What it does:**
- ✓ Standardizes dates to ISO 8601 (YYYY-MM-DD)
- ✓ Normalizes phone numbers (removes formatting)
- ✓ Converts boolean representations to JSON booleans (true/false)
- ✓ Strips currency symbols ($, €, £) and percent signs (%)
- ✓ Normalizes names to Title Case
- ✓ Uppercases codes/identifiers
- ✓ Removes formatting from numbers (preserves leading zeros)
- ✓ Trims whitespace and removes invisible Unicode characters
- ✓ Converts null-like values ("N/A", "blank", etc.) to JSON null

**What it does NOT do:**
- ✗ Does not map to canonical schema (that's LLMMapper's job)
- ✗ Does not build structure (that's StructuralComposer's job)
- ✗ Does not change field names (already normalized by FieldNormalizer)

## Installation

```bash
cd ValueNormalizer
pip install -r requirements.txt
```

**Dependencies:** `python-dateutil` (for flexible date parsing)

## Usage

### Single File Processing

Process a single `field_normalizer_results.jsonl` file:

```bash
python main.py --input "C:\Path\To\FieldNormalizer\outputs\PATIENT_NAME\field_normalizer_results.jsonl"
```

Output: `outputs/PATIENT_NAME/value_normalizer_results.jsonl`

### Batch Processing

Process all patient folders in FieldNormalizer outputs directory:

```bash
python main.py --field-normalizer-dir "C:\Path\To\FieldNormalizer\outputs"
```

Output: `outputs/{PATIENT_NAME}/value_normalizer_results.jsonl` for each patient

### Custom Output Directory

```bash
python main.py --input "path/to/file.jsonl" --output-dir "C:\Custom\Output"
```

### Verbose Logging

```bash
python main.py --input "path/to/file.jsonl" -v
```

## Normalization Rules

### Rule 1: Whitespace Normalization
**Applies to:** All values

- Trim leading/trailing whitespace
- Remove tabs, newlines, invisible Unicode characters
- Collapse multiple spaces to single space

**Examples:**
```
"  ALEX  " → "ALEX"
"THOMPSON\t\n" → "THOMPSON"
"Dental     Plan" → "Dental Plan"
```

### Rule 2: Null Value Conversion
**Applies to:** All fields

Convert empty/placeholder values to JSON `null`:

**Recognized null values:**
- Empty string: `""`
- Placeholders: `"N/A"`, `"NA"`, `"None"`, `"null"`, `"blank"`, `"--"`, `"unknown"`
- Whitespace: `"   "`, `"\t"`, `"\n"`

**Examples:**
```
"N/A" → null
"--" → null
"" → null
```

### Rule 3: Date Normalization
**Applies to:** Fields matching `*_date`, `*_dob`, `*_birth`, `*_effective`, etc.

Convert all date formats to **ISO 8601 (YYYY-MM-DD)**:

**Supported formats:**
- US: `03/15/1990`, `3-15-90`
- European: `26/07/1999`, `26-07-1999`
- ISO: `1990-03-15` (already normalized)
- Compact: `19990726`
- Verbose: `July 26, 1999`, `26 Jul 1999`

**Examples:**
```
"03/15/1990" → "1990-03-15"
"3-15-90" → "1990-03-15"
"March 15, 1990" → "1990-03-15"
"1990-03-15" → "1990-03-15" (no change)
```

**Date format assumption:** US format (MM/DD/YYYY) for ambiguous dates like `01/02/2023`

### Rule 4: Boolean Normalization
**Applies to:** Fields matching `*_status`, `*_active`, `is_*`, `has_*`, etc.

Convert to JSON boolean (`true` or `false`):

**True values:** `"Yes"`, `"Y"`, `"1"`, `"T"`, `"True"`, `"Active"` (case-insensitive)
**False values:** `"No"`, `"N"`, `"0"`, `"F"`, `"False"`, `"Inactive"` (case-insensitive)

**Examples:**
```
"Active" → true
"Inactive" → false
"Yes" → true
"N" → false
```

### Rule 5: Name Normalization
**Applies to:** Fields matching `*_name`, `*_first_name`, `*_last_name`, etc.

Convert to **Title Case**:

**Examples:**
```
"ALEX" → "Alex"
"THOMPSON" → "Thompson"
"o'connor" → "O'Connor"
"mcdonald" → "Mcdonald"
```

### Rule 6: Code/ID Normalization
**Applies to:** Fields matching `*_code`, `*_id`, `*_number`, etc.

- **Codes:** Convert to UPPERCASE (`"tx1"` → `"TX1"`)
- **IDs:** Preserve format, clean whitespace (`"  987654321  "` → `"987654321"`)
- **Leading zeros:** Always preserved (`"0044"` → `"0044"`)

**Examples:**
```
"tx1" → "TX1" (code field)
"  987654321  " → "987654321" (ID field)
"0044" → "0044" (section code, leading zero preserved)
```

### Rule 7: Currency/Percentage Normalization
**Applies to:** Values with `$`, `€`, `£`, `%` symbols

Strip symbols, preserve numbers:

**Examples:**
```
"$25.00" → "25.00"
"100%" → "100"
"€50" → "50"
```

### Rule 8: Phone Number Normalization
**Applies to:** Fields matching `*_phone`, `*_mobile`, `*_fax`, etc.

Remove formatting, preserve extensions:

**Examples:**
```
"(555) 123-4567" → "5551234567"
"+1-555-123-4567" → "5551234567"
"555.123.4567 ext. 890" → "5551234567 ext. 890"
```

### Rule 9: Generic Normalization
**Applies to:** Unrecognized field types

Only whitespace normalization (trim, collapse spaces).

## Input/Output Format

### Input (from FieldNormalizer)
```jsonl
{"field": "patient_first_name", "value": "ALEX", "source_file": "data.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_date_of_birth", "value": "03/15/1990", "source_file": "data.json", "source_line": 1, "confidence": 0.95}
{"field": "policies_status", "value": "Active", "source_file": "data.json", "source_line": 1, "confidence": 0.95}
```

### Output (ValueNormalizer)
```jsonl
{"field": "patient_first_name", "value": "Alex", "source_file": "data.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_date_of_birth", "value": "1990-03-15", "source_file": "data.json", "source_line": 1, "confidence": 0.95}
{"field": "policies_status", "value": true, "source_file": "data.json", "source_line": 1, "confidence": 0.95}
```

**Notes:**
- Output is flat JSONL, exactly 1:1 with input lines
- Only the `value` field is modified
- All metadata (`field`, `source_file`, `source_line`, `confidence`) preserved
- Field names are left exactly as normalized by FieldNormalizer

## Architecture

### File Structure
```
ValueNormalizer/
├── main.py              # CLI entry point
├── normalizer.py        # Core ValueNormalizer class
├── utils.py             # JSONL I/O, logging
├── helpers/
│   ├── date_parser.py   # Date normalization
│   ├── phone_parser.py  # Phone number normalization
│   ├── type_detector.py # Field/value type detection
│   └── patterns.py      # Regex patterns, constants
├── requirements.txt
└── README.md
```

### Design Principles
- **Streaming architecture:** Generator-based for memory efficiency
- **Modular helpers:** Complex logic (dates, phones) isolated in helper modules
- **Type detection:** Field name patterns + value content heuristics
- **Fail-safe:** Parse failures return cleaned original value
- **Logging:** DEBUG for individual decisions, INFO for progress, WARNING for fallbacks

## Error Handling

### Parse Failures
If a value cannot be parsed (e.g., invalid date, corrupted text):
- Log a warning
- Return the whitespace-normalized original value
- Continue processing (don't crash)

### Invalid JSON
If a JSONL line is malformed:
- Log a warning with line number
- Skip the line
- Continue processing

### Missing Files
If input file doesn't exist:
- Log an error
- Exit with code 1

## Performance

- **Memory usage:** Constant (streaming, one entry at a time)
- **Throughput:** 1000s of entries/second (I/O bound)
- **Large files:** Can handle multi-GB files with minimal RAM

## Pipeline Context

```
PreParser → Extractor → FieldNormalizer → ValueNormalizer → Simplifier → Chunker → Embedder
```

**Input:** `field_normalizer_results.jsonl` (normalized field names)
**Output:** `value_normalizer_results.jsonl` (normalized values)
**Next stage:** Simplifier (converts JSONL to flat `field: value` text)

## Examples

### Example 1: Date Normalization
```bash
# Input
{"field": "patient_dob", "value": "03/15/1990", ...}

# Output
{"field": "patient_dob", "value": "1990-03-15", ...}
```

### Example 2: Name + Boolean
```bash
# Input
{"field": "patient_first_name", "value": "ALEX", ...}
{"field": "policies_active", "value": "Yes", ...}

# Output
{"field": "patient_first_name", "value": "Alex", ...}
{"field": "policies_active", "value": true, ...}
```

### Example 3: Currency + Percentage
```bash
# Input
{"field": "deductible_amount", "value": "$50.00", ...}
{"field": "coinsurance_rate", "value": "20%", ...}

# Output
{"field": "deductible_amount", "value": "50.00", ...}
{"field": "coinsurance_rate", "value": "20", ...}
```

## Testing

Run with verbose logging to see normalization decisions:

```bash
python main.py --input "path/to/file.jsonl" -v
```

Check output for:
- Dates converted to YYYY-MM-DD
- Booleans converted to true/false (not strings)
- Names in Title Case
- Codes in UPPERCASE
- Whitespace cleaned
- Null values converted to JSON null

## Troubleshooting

**Issue:** Dates not parsing correctly
- **Solution:** Check date format assumption (US vs European). Modify `helpers/date_parser.py` if needed.

**Issue:** Names not properly capitalized
- **Solution:** Add special cases to `_normalize_name()` in `normalizer.py`

**Issue:** Field type not detected
- **Solution:** Add pattern to `FIELD_PATTERNS` in `helpers/patterns.py`

**Issue:** Unicode characters mangled
- **Solution:** Ensure input files are UTF-8 encoded

## License

This is an internal pipeline component. No external distribution.
