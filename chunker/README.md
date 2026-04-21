# Chunker

Semantic chunking tool for dental insurance data processing pipeline.

## Overview

The Chunker is Stage 5 of the insurance verification pipeline:

```
PreParser → Extractor → Field Normalizer → Value Normalizer → Simplifier → Chunker → Embedder
```

## Purpose

The Chunker takes simplified field-value text files and groups related lines into semantic chunks based on:
- Entity boundary detection (repeating high-level keys)
- Hierarchical relationships (grouping related fields)
- Natural data structures (patients, benefit categories, procedures, etc.)

## Input/Output

**Input:** `simplifier_results.txt` files from the Simplifier project
- Format: One `field: value` pair per line
- Example: `patient_first_name: Alex`

**Output:** `chunker_results.jsonl` files with semantic chunks
- Format: One JSON object per line (JSONL)
- Each chunk includes:
  - `chunk_id`: Sequential chunk number
  - `chunk_type`: Type of entity (patient_policy, benefit_category, etc.)
  - `entity_id`: Human-readable identifier
  - `line_count`: Number of lines in chunk
  - `start_line`: Starting line number
  - `end_line`: Ending line number
  - `lines`: Array of original lines

## Usage

### Process a single file:
```bash
python main.py --input "C:\Path\To\Simplifier\outputs\PATIENT_FOLDER\simplifier_results.txt"
```

### Process all patient folders from Simplifier:
```bash
python main.py --simplifier-dir "C:\Path\To\Simplifier\outputs"
```

### With options:
```bash
python main.py --input "file.txt" --output-dir "custom_output" --max-chunk-size 1000 -v
```

## Command Line Options

- `--input PATH`: Process a single simplifier_results.txt file
- `--simplifier-dir PATH`: Process all patient folders in Simplifier outputs directory
- `--output-dir PATH`: Custom output directory (default: ./outputs)
- `--max-chunk-size N`: Maximum lines per chunk (default: 500)
- `-v, --verbose`: Enable verbose logging

## Output Structure

The output maintains the same folder structure as the input:

```
Chunker/
└── outputs/
    └── JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/
        └── chunker_results.jsonl
```

## Chunk Types

The chunker automatically detects and classifies chunks as:

- **patient_policy**: Patient insurance policy records
- **benefit_category**: Benefit categories (Oral Exams, Crowns, etc.)
- **plan_details**: Plan information with accumulators
- **claims_benefits**: Claims and benefits summary
- **procedure_history**: Historical procedure records
- **meta_information**: Web scraping metadata

## Example Output

```json
{
  "chunk_id": 1,
  "chunk_type": "patient_policy",
  "entity_id": "patient_987654321_Alex_Thompson",
  "line_count": 13,
  "start_line": 1,
  "end_line": 13,
  "lines": [
    "patient_subscriber_id: 987654321",
    "patient_last_name: Thompson",
    "patient_first_name: Alex",
    ...
  ]
}
```

## Algorithm

The chunker uses semantic boundary detection:

1. **Boundary Detection**: Identifies chunk boundaries when:
   - A high-level entity key repeats (e.g., `patient_subscriber_id`, `categories_name`)
   - A new entity type starts
   - Maximum chunk size is reached (safety limit)

2. **Type Classification**: Determines chunk type based on key indicators

3. **Entity ID Generation**: Creates meaningful IDs from chunk content:
   - `patient_987654321_Alex_Thompson`
   - `category_2_Prophylaxis`
   - `procedure_D0120`

## Statistics

Example processing results:
- **Input:** 1,637 lines
- **Output:** 40 semantic chunks
- **Average:** 40.9 lines per chunk
- **Types:**
  - 24 benefit categories
  - 9 procedure history chunks
  - 5 patient policies
  - 1 plan details
  - 1 claims/benefits

## Requirements

- Python 3.10+
- No external dependencies (uses only standard library)

## Integration

The Chunker follows the same pattern as sibling projects:
- Reads from previous step's output directory
- Maintains patient folder naming convention
- Outputs to consistent location for next pipeline stage
