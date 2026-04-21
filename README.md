# Insurance Verification Pipeline

A modular, single-responsibility ETL pipeline for transforming raw dental insurance portal output into structured, queryable embeddings stored in a pgvector database. Each stage is an independent Python CLI tool with a clearly defined input format, output format, and a documented list of what it deliberately does NOT do.

## The Problem This Solves

Dental offices need to verify a patient's insurance coverage before appointments: deductibles remaining, what procedures are covered, which providers are in-network. The data lives in insurance portal websites, but each carrier's portal spits out a different mix of JSON API responses, HTML benefit pages, and scanned PDFs. Extracting and querying this data by hand is slow and error-prone.

This pipeline automates that process end-to-end: raw portal files go in, queryable embeddings come out, and front-desk staff can ask natural-language questions like *"Is patient covered for a crown? What's her remaining annual maximum?"*

---

## Pipeline Overview

<div align="center">
  <img src="./pipeline-overview.svg" alt="Pipeline Overview" width="760"/>
</div>

---

## End-to-End Walkthrough

This walkthrough traces a single patient through every stage so you can see exactly what each step does to the data and why each transformation exists.

**Test patient:** Jane Doe, subscriber ID `100234567`, DOB `1985-03-15`, Acme Corporation Ltd dental plan (PPO, group `100001`). Her portal folder is named `JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/` and contains three files downloaded from the insurance portal: `associatedMembers.json`, `benefits.json`, and a scanned explanation-of-benefits PDF.

---

### Stage 0 — PreParser

**The problem:** Insurance portals export data in completely different shapes. `associatedMembers.json` is a deeply nested JSON array. `benefits.json` is another JSON structure with a different nesting scheme. The EOB is a scanned PDF. Downstream stages expect plain text; they can't read nested JSON or binary PDF.

**What it does:** Detects each file's type and routes it to the right handler. JSON files are flattened to dotted notation. PDFs are parsed with pdfplumber; any embedded images are OCR'd with Tesseract. HTML pages are scraped to extract headings, tables, and paragraphs. The result is one JSONL record per source file containing its full text.

**Input:** Raw portal folder `JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/`
```
associatedMembers.json    ← nested JSON with member roster
benefits.json             ← nested JSON with dental benefit rules
EOB_2025_Q4.pdf           ← scanned explanation-of-benefits document
```

**Output:** `preparser/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/results.jsonl`
```json
{"filename": "associatedMembers.json", "type": "json", "text": "[0].subscriberId: 100234567\n[0].lastName: DOE\n[0].firstName: JANE\n[0].dateOfBirth: 1985-03-15\n[0].corpCode: TX1\n[0].policies[0].groupNumber: 100001\n[0].policies[0].status: Active\n...", "file_size_mb": 0.05}
{"filename": "benefits.json", "type": "json", "text": "[0].subscriberId: 100234567\n[0].lastName: DOE\n[0].planType: PPO\n[0].accumulators[0].code: SDAMAX\n[0].accumulators[0].amount.individual.in_network: 2000\n[0].accumulators[0].remaining.individual.in_network: 1689\n...", "file_size_mb": 0.18}
{"filename": "EOB_2025_Q4.pdf", "type": "pdf", "text": "--- Page 1 ---\nEXPLANATION OF BENEFITS\nPatient: Jane Doe\nService Date: 2025-10-07\nProcedure: Prophylaxis (D1110)\nBilled: $125.00  Plan Paid: $125.00  Patient Owes: $0.00\n...", "file_size_mb": 0.42}
```

**Run it:**
```bash
python preparser/main.py \
  --input-dir "./data/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00" \
  --output-dir "./preparser/outputs"
```

---

### Stage 1 — Extractor

**The problem:** The flattened text still uses whatever field names the portal chose: `[0].subscriberId`, `PATIENT.DOB`, `firstName`, `plan_policies_policy_type`. There is no consistent schema across carriers. The extractor reads this text and produces a normalized stream of `(field, value)` pairs by applying a combination of key-value line parsing and regex pattern matching.

**What it does NOT do:** It does not rename fields or normalize values. That is the job of the next two stages.

**Input:** `results.jsonl` from PreParser (the `text` field of each record is what the extractor reads line by line)

**Output:** `extractor/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/extractor_results.jsonl`
```json
{"field": "patient_subscriber_id", "value": "100234567", "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_last_name",     "value": "DOE",       "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_first_name",    "value": "JANE",      "source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "patient_date_of_birth", "value": "1985-03-15","source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "plan_policies.group_number", "value": "100001","source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
{"field": "plan_policies.policy_type",  "value": "Dental","source_file": "associatedMembers.json", "source_line": 1, "confidence": 0.95}
```

**Run it:**
```bash
python extractor/main.py \
  --input "./preparser/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/results.jsonl" \
  --output "./extractor/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00"
```

---

### Stage 2 — Field Normalizer

**The problem:** The extractor output still has inconsistent field name formats from different source files. One file gives `plan-policies.group_number` (kebab-case with a dot), another gives `planPoliciesGroupNumber` (camelCase). Downstream stages need a single consistent schema.

**What it does:** Purely syntactic transformations: no lookups, no semantic mapping. Rules applied in order: camelCase splits to snake_case, hyphens and dots become underscores, everything is lowercased, duplicate underscores are collapsed.

**Input:** `extractor_results.jsonl`
```json
{"field": "plan-policies.group_number", "value": "100001", ...}
{"field": "patientFirstName",           "value": "JANE",   ...}
{"field": "PATIENT.DOB",                "value": "1985-03-15", ...}
```

**Output:** `field-normalizer/outputs/.../field_normalizer_results.jsonl`
```json
{"field": "plan_policies_group_number", "value": "100001", ...}
{"field": "patient_first_name",         "value": "JANE",   ...}
{"field": "patient_dob",                "value": "1985-03-15", ...}
```

**Run it:**
```bash
python field-normalizer/main.py \
  --input "./extractor/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/extractor_results.jsonl"
```

---

### Stage 3 — Value Normalizer

**The problem:** The same concept arrives in dozens of formats depending on the carrier. Dates appear as `"07/26/1985"`, `"1985-07-26"`, `"Jul 26, 1985"`. Booleans arrive as `"True"`, `"true"`, `"YES"`, `"1"`. Null-like values arrive as `"N/A"`, `"--"`, `""`, `"None"`. If these inconsistencies reach the embedder, the model encodes `"True"` and `"true"` as slightly different vectors even though they mean the same thing.

**What it does:** Detects the semantic type of each value (date, phone, boolean, null-like, name) and normalizes it. Dates become ISO 8601. Booleans become JSON `true`/`false`. Null-like strings become JSON `null`. Names become Title Case.

**Input:** `field_normalizer_results.jsonl`
```json
{"field": "patient_date_of_birth", "value": "07/26/1985", ...}
{"field": "policies_status",       "value": "TRUE",       ...}
{"field": "patient_last_name",     "value": "DOE",        ...}
{"field": "last_service_date",     "value": "N/A",        ...}
```

**Output:** `value-normalizer/outputs/.../value_normalizer_results.jsonl`
```json
{"field": "patient_date_of_birth", "value": "1985-07-26", ...}
{"field": "policies_status",       "value": true,         ...}
{"field": "patient_last_name",     "value": "Doe",        ...}
{"field": "last_service_date",     "value": null,         ...}
```

**Run it:**
```bash
python value-normalizer/main.py \
  --input "./field-normalizer/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/field_normalizer_results.jsonl"
```

---

### Stage 4 — Simplifier

**The problem:** JSONL records with metadata fields (`source_file`, `source_line`, `confidence`) are efficient for processing but verbose for embedding. A language model doesn't need to see `"source_file": "benefits.json"` and `"confidence": 0.95` repeated thousands of times; that noise degrades retrieval quality.

**What it does:** Converts each JSONL record to a plain `field: value` line, dropping any record whose value is `null` or empty. The output is a lean, human-readable text file that can be inspected by eye and fed directly to the chunker.

**Input:** `value_normalizer_results.jsonl`
```json
{"field": "patient_subscriber_id", "value": "100234567", ...}
{"field": "patient_last_name",     "value": "Doe",       ...}
{"field": "last_service_date",     "value": null,        ...}
{"field": "policies_status",       "value": true,        ...}
```

**Output:** `simplifier/outputs/.../simplifier_results.txt`
```
patient_subscriber_id: 100234567
patient_last_name: Doe
patient_first_name: Jane
patient_date_of_birth: 1985-03-15
plan_policies_group_number: 100001
plan_policies_policy_type: Dental
policies_status: True
policies_effective_date: 2025-01-01
plan_policies_group_name: Acme Corporation Ltd
```
*(null rows like `last_service_date` are silently dropped)*

**Run it:**
```bash
python simplifier/main.py \
  --input "./value-normalizer/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/value_normalizer_results.jsonl"
```

---

### Stage 5 — Chunker

**The problem:** The simplified text for a patient with a full benefit schedule can be thousands of lines long: one giant flat file covering member info, deductibles, every covered procedure, and procedure history. Embedding the whole file as one vector would make retrieval meaningless. But splitting it at arbitrary line counts would break semantic units (e.g., splitting a benefit category's coverage rules from its procedure codes).

**What it does:** Reads the flat text and groups lines into semantically coherent chunks by detecting entity boundaries: `patient_subscriber_id` signals a new patient/policy block, `categories_name` signals a new benefit category, `procedure_categories_last_service_date` signals procedure history. Each chunk gets a type label and an entity ID so the embedder can store them with rich metadata.

**Input:** `simplifier_results.txt` (the flat text from Stage 4)

**Output:** `chunker/outputs/.../chunker_results.jsonl`
```json
{"chunk_id": 1, "chunk_type": "patient_policy", "entity_id": "patient_100234567_Jane_Doe", "line_count": 13, "lines": ["patient_subscriber_id: 100234567", "patient_last_name: Doe", "patient_first_name: Jane", "patient_date_of_birth: 1985-03-15", "plan_policies_group_number: 100001", "plan_policies_policy_type: Dental", "policies_status: True", "policies_effective_date: 2025-01-01", "plan_policies_group_name: Acme Corporation Ltd", ...]}
{"chunk_id": 5, "chunk_type": "benefit_category", "entity_id": "category_2_Prophylaxis", "line_count": 12, "lines": ["categories_name: Prophylaxis", "categories_code: 1110", "insurance_categories_coinsurance_in_network: 100", "benefit_categories_limitations_rules_occurrences: 2", "benefit_categories_limitations_rules_unit: benefitPeriod", ...]}
```

**Run it:**
```bash
python chunker/main.py \
  --input "./simplifier/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/simplifier_results.txt"
```

---

### Stage 6 — Embedder

**The problem:** The chunks are structured text, but the front desk needs to ask natural-language questions against this data. The bridge is a vector database: embed each chunk, store it alongside the chunk text, then use cosine similarity to retrieve the most relevant chunks for any query.

**What it does:** Sends each chunk's text to a locally running Ollama embedding model, receives the vector, and inserts a row into a PostgreSQL table that has a `pgvector` HNSW index. At query time, the same embedding model encodes the question and the index finds the nearest chunks in milliseconds.

**Input:** `chunker_results.jsonl`

**Stored to:** `insurance_verification.chunk_embeddings` (PostgreSQL + pgvector)
```
id  | chunk_id | chunk_type     | entity_id                    | content                          | embedding
----+----------+----------------+------------------------------+----------------------------------+-----------
 1  |        1 | patient_policy | patient_100234567_Jane_Doe   | patient_subscriber_id: 100234567 | [0.021, ...]
 5  |        5 | benefit_category | category_2_Prophylaxis     | categories_name: Prophylaxis...  | [0.034, ...]
```

**Run it:**
```bash
python embedder/main.py \
  --input "./chunker/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/chunker_results.jsonl"
```

**Query example:**
```python
# "What is Jane Doe's remaining annual maximum?"
# → embedding retrieves chunk_type=patient_policy, entity_id=patient_100234567_Jane_Doe
# → LLM reads: accumulators_remaining_individual_in_network: 1689
# → Answer: "$1,689 remaining out of a $2,000 annual maximum"
```

---

## Running the Full Pipeline

### Prerequisites

- Python 3.10+
- Tesseract OCR (for image/PDF OCR in preparser): [Windows installer](https://github.com/UB-Mannheim/tesseract/wiki)
- PostgreSQL 16 with pgvector extension (or Docker)
- Ollama running locally with an embedding model installed

### 1. Start the database

```bash
cd embedder
docker-compose up -d postgres
```

### 2. Install dependencies

```bash
pip install -r preparser/requirements.txt
pip install -r embedder/requirements.txt
pip install -r value-normalizer/requirements.txt
# extractor, field-normalizer, simplifier, chunker use stdlib only
```

### 3. Run the pipeline end to end

```bash
PATIENT_DIR="./data/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00"

# Stage 0: Convert raw files to flat text
python preparser/main.py \
    --input-dir "$PATIENT_DIR" \
    --output-dir "./preparser/outputs"

PREPARSER_OUT="./preparser/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/results.jsonl"

# Stage 1: Extract (field, value) tuples
python extractor/main.py --input "$PREPARSER_OUT" \
    --output "./extractor/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00"

# Stages 2-6
python field-normalizer/main.py \
    --input "./extractor/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/extractor_results.jsonl"

python value-normalizer/main.py \
    --input "./field-normalizer/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/field_normalizer_results.jsonl"

python simplifier/main.py \
    --input "./value-normalizer/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/value_normalizer_results.jsonl"

python chunker/main.py \
    --input "./simplifier/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/simplifier_results.txt"

python embedder/main.py \
    --input "./chunker/outputs/JANE_DOE_TESTINS_FB_2025-01-15_09-30-00/chunker_results.jsonl"
```

---

## Design Philosophy

Each stage is a single-responsibility CLI tool that:
- Reads from a file or directory argument
- Writes to an output directory
- Has a documented interface (what goes in, what comes out)
- Lists explicitly what it does NOT do (to enforce single responsibility)
- Handles errors per-record, not per-run (one bad record doesn't kill the batch)
- Uses generator-based streaming I/O (constant memory regardless of dataset size)

This makes each stage independently testable and replaceable. The field-normalizer does only syntactic normalization; semantic field mapping belongs to a separate stage. The simplifier only drops nulls; it does not normalize. Each boundary is intentional.

---

## Stage Summary

| Stage | Input | Output | Key Dependencies |
|-------|-------|--------|-----------------|
| `preparser/` | Raw portal folder (JSON/HTML/PDF/images) | `results.jsonl` per file | pdfplumber, pytesseract, BeautifulSoup |
| `extractor/` | `results.jsonl` | `extracted.jsonl` | stdlib only |
| `field-normalizer/` | `extracted.jsonl` | `fields_normalized.jsonl` | stdlib + `re` |
| `value-normalizer/` | `fields_normalized.jsonl` | `values_normalized.jsonl` | `python-dateutil` |
| `simplifier/` | `values_normalized.jsonl` | `simplified.txt` | stdlib only |
| `chunker/` | `simplified.txt` | `chunks.jsonl` | stdlib only |
| `embedder/` | `chunks.jsonl` | PostgreSQL rows | `psycopg`, `requests` |

---

## Configuration

The only stage requiring external configuration is `embedder/`. Edit `embedder/config.yaml`:

```yaml
ollama:
  base_url: "http://localhost:11434"
  model: "mxbai-embed-large"   # or nomic-embed-text, etc.

database:
  host: "localhost"
  port: 5433
  database: "insurance_verification"
  user: "postgres"
  password: "your-postgres-password"
```

---

## Data Format

**Patient folder naming convention:**
```
LASTNAME_FIRSTNAME_CARRIER_YYYY-MM-DD_HH-MM-SS/
```

**Intermediate file formats:**
- `results.jsonl` (preparser): `{"filename": "...", "type": "json", "text": "...", "file_size_mb": 0.05}`
- `extracted.jsonl`: `{"field": "...", "value": "...", "source_file": "...", "confidence": 0.95}`
- `chunks.jsonl`: `{"chunk_type": "benefit_category", "entity_id": "...", "lines": [...], "chunk_id": 5}`

---

## Project Structure

```
insurance-verification-pipeline/
├── preparser/          # Stage 0: Raw files → flat text JSONL
│   ├── main.py
│   ├── requirements.txt
│   ├── README.md
│   └── preparser/      # Python package
│       ├── core.py
│       ├── config.py
│       ├── handlers/
│       └── ...
├── extractor/          # Stage 1: Flat text → (field, value) tuples
│   ├── main.py
│   ├── extractor.py
│   ├── parsers.py
│   ├── field_mapper.py
│   └── README.md
├── field-normalizer/   # Stage 2: Syntactic field name normalization
│   ├── main.py
│   ├── normalizer.py
│   └── README.md
├── value-normalizer/   # Stage 3: Type-aware value normalization
│   ├── main.py
│   ├── normalizer.py
│   ├── helpers/
│   └── README.md
├── simplifier/         # Stage 4: JSONL → flat "field: value" text
│   ├── main.py
│   ├── normalizer.py
│   └── README.md
├── chunker/            # Stage 5: Text → semantic chunks
│   ├── main.py
│   ├── chunker.py
│   ├── markdown_chunker.py
│   └── README.md
└── embedder/           # Stage 6: Chunks → pgvector
    ├── main.py
    ├── embedder.py
    ├── config.yaml
    ├── recreate_table.py
    └── README.md
```
