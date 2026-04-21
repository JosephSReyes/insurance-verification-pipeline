# Embedder

Embeds chunked insurance data using Ollama and stores vectors in PostgreSQL with pgvector extension.

## Overview

The Embedder is part of an insurance data processing pipeline:
1. **ValueNormalizer** - Normalizes raw insurance data
2. **Simplifier** - Simplifies normalized data to field:value format
3. **Chunker** - Groups simplified data into semantic chunks
4. **Embedder** (this project) - Generates embeddings and stores in vector database

## Features

- Generates embeddings using Ollama with local models (mxbai-embed-large)
- Stores embeddings in PostgreSQL with pgvector extension
- Supports batch processing of multiple patients
- Configurable via YAML file
- Automatic retry logic for API calls
- HNSW indexing for fast similarity search

## Prerequisites

1. **PostgreSQL with pgvector**
   - Docker container: `insurance-verification-postgres`
   - Database: `insurance_verification`
   - Port: 5433

2. **Ollama**
   - Running locally on port 11434
   - Model: `mxbai-embed-large:latest`

3. **Python 3.11+**

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Verify Ollama is running and model is available
curl http://localhost:11434/api/tags
```

## Configuration

Edit `config.yaml` to customize:
- Ollama URL and model
- Database connection settings
- Batch size and retry logic
- Vector dimensions (1024 for mxbai-embed-large)

## Usage

### Process a single file

```bash
python main.py --input "C:\Path\To\Chunker\outputs\PATIENT_NAME\chunker_results.jsonl"
```

### Process all patients from Chunker outputs

```bash
python main.py --chunker-dir "C:\Path\To\Chunker\outputs"
```

### Use custom config

```bash
python main.py --input "chunker_results.jsonl" --config "custom_config.yaml"
```

### Enable verbose logging

```bash
python main.py --input "chunker_results.jsonl" -v
```

## Database Schema

The embedder creates a `chunk_embeddings` table with:
- `id` - Primary key
- `chunk_id` - Original chunk ID from chunker
- `chunk_type` - Type of chunk (patient_policy, benefit_category, etc.)
- `entity_id` - Entity identifier
- `patient_name` - Patient folder name
- `source_file` - Source file path
- `chunk_text` - Full text of the chunk
- `embedding` - Vector embedding (1024 dimensions)
- `line_count`, `start_line`, `end_line` - Chunk metadata
- `created_at` - Timestamp

Indexes:
- HNSW index on `embedding` for cosine similarity search
- B-tree index on `patient_name` for filtering

## Example Workflow

```bash
# 1. Process chunks through Chunker first
python chunker/main.py --simplifier-dir "C:\path\to\simplifier\outputs"

# 2. Embed the chunks
python embedder/main.py --chunker-dir "C:\path\to\chunker\outputs"
```

## Querying Embeddings

Example SQL for similarity search:

```sql
-- Find similar chunks using cosine similarity
SELECT chunk_id, chunk_type, entity_id, patient_name,
       1 - (embedding <=> '[your_query_vector]'::vector) as similarity
FROM chunk_embeddings
WHERE patient_name = 'JANE_DOE_TESTINS_FB_2025-01-15_09-30-00'
ORDER BY embedding <=> '[your_query_vector]'::vector
LIMIT 10;
```

## Error Handling

- Automatic retry (3 attempts) for Ollama API calls
- Skips invalid chunks and continues processing
- Detailed logging for debugging
- Graceful shutdown on Ctrl+C

## Performance

- Batch processing of multiple patients
- HNSW indexing for fast vector search
- Configurable batch size to balance speed vs memory
