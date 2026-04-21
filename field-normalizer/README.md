# FieldNormalizer

**Syntactic Field Name Cleaner**

Normalizes field names from Extractor output to consistent format.

## Purpose

FieldNormalizer performs **syntactic cleanup only** - it does NOT:
- ✗ Map to canonical schema
- ✗ Interpret semantic meaning
- ✗ Make assumptions about field purpose
- ✗ Restructure data
- ✗ Use LLMs or AI

It ONLY:
- ✓ Converts to snake_case
- ✓ Replaces dots with underscores
- ✓ Removes special characters
- ✓ Lowercases everything
- ✓ Updates the `field` key value

## Pipeline Position

1. **PreParser** → Raw files converted to flat text
2. **Extractor** → Raw fields with inconsistent naming
3. **FieldNormalizer** → Cleaned field names ← *You are here*
4. **ValueNormalizer** → Normalizes values
5. **Simplifier** → Flat text for chunking

## Installation

No dependencies required. Pure Python stdlib.

No install step needed.

## Usage

### Process a single extractor_results.jsonl file

```bash
python main.py --input "C:\Path\To\Patient\Folder\extractor_results.jsonl"
```

### Process all patient folders from Extractor outputs

```bash
python main.py --extractor-dir "C:\path\to\extractor\outputs"
```

### Custom output directory

```bash
python main.py --input "C:\Path\To\extractor_results.jsonl" --output-dir "C:\Custom\Output"
```

### Verbose logging

```bash
python main.py --input "C:\Path\To\extractor_results.jsonl" -v
```

## Examples

### Input
```json
{"field": "patient_subscriber_id", "value": "987654321", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patientFirstName", "value": "ALEX", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "policies.reference_id", "value": "ABC123", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "plan-policies.group_number", "value": "100001", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "PATIENT.DOB", "value": "1990-03-15", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
```

### Output
```json
{"field": "patient_subscriber_id", "value": "987654321", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_first_name", "value": "ALEX", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "policies_reference_id", "value": "ABC123", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "plan_policies_group_number", "value": "100001", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_dob", "value": "1990-03-15", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
```

## Normalization Rules

| Input | Output | Rule |
|-------|--------|------|
| `patientFirstName` | `patient_first_name` | camelCase → snake_case |
| `policies.reference_id` | `policies_reference_id` | dots → underscores |
| `PATIENT.FIRST.NAME` | `patient_first_name` | uppercase → lowercase, dots → underscores |
| `plan-policies.group_number` | `plan_policies_group_number` | hyphens → underscores |
| `patient_first_name` | `patient_first_name` | no change (already clean) |
| `Patient__First___Name` | `patient_first_name` | multiple underscores → single |

## Output Format

Output is JSONL (same format as input):
- Updates `field` key value to normalized version
- All other fields unchanged (value, source_file, source_line, confidence)

## Architecture

```
FieldNormalizer/
├── main.py         # CLI entry point
├── normalizer.py   # Syntactic field name cleaner
├── utils.py        # read_jsonl, write_jsonl
└── README.md
```

Simple, focused, no dependencies, no AI.

## Next Steps

After FieldNormalizer, the **ValueNormalizer** stage normalizes the values themselves:
- Dates to ISO 8601
- Booleans to JSON `true`/`false`
- Null-like strings to JSON `null`
- Names to Title Case
