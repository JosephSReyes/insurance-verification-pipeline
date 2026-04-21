# Simplifier

Stage 4 of the insurance verification pipeline. Converts ValueNormalizer JSONL output into flat `field: value` text lines, dropping any rows where the value is null, empty, or missing.

## What it does

- Reads `values_normalized.jsonl` (one JSON object per line)
- Emits `field: value` text lines for records with non-null values
- Drops records where `value` is `null`, `""`, or the key is absent
- Streams: constant memory usage regardless of file size

## What it does NOT do

- Does not normalize field names (that is Stage 2: field-normalizer)
- Does not normalize values (that is Stage 3: value-normalizer)
- Does not group or chunk lines (that is Stage 5: chunker)
- Does not apply any LLM or AI logic

## Input format

`values_normalized.jsonl` (one JSON object per line from value-normalizer):

```json
{"field": "yearly_maximum", "value": "$2500", "source_file": "bcbs_response.json", "confidence": 0.95}
{"field": "deductible_used", "value": null, "source_file": "bcbs_response.json", "confidence": 0.80}
```

## Output format

One `field: value` line per non-null record:

```
yearly_maximum: $2500
```

(The `deductible_used: null` line is dropped.)

## Usage

```bash
# Single file
python main.py --input values_normalized.jsonl --output simplified.txt

# Batch mode (processes all patient folders under ./data)
python main.py --batch --input ./data --output ./data

# Verbose logging
python main.py --input values_normalized.jsonl --output simplified.txt --verbose
```

## Arguments

| Argument | Description |
|----------|-------------|
| `--input` | Input JSONL file (or data directory in batch mode) |
| `--output` | Output text file (or data directory in batch mode) |
| `--batch` | Process all patient folders in the input directory |
| `--verbose` | Enable DEBUG logging |

## Dependencies

None. Python stdlib only.
