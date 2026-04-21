-- Script to recreate chunk_embeddings table with new vector dimensions (768 for nomic-embed-text)
-- WARNING: This will delete all existing embeddings!

-- Drop the existing table
DROP TABLE IF EXISTS chunk_embeddings CASCADE;

-- Create the new table with 768-dimensional vectors
CREATE TABLE chunk_embeddings (
    id SERIAL PRIMARY KEY,
    chunk_id INTEGER NOT NULL,
    chunk_type VARCHAR(100),
    entity_id VARCHAR(255),
    patient_name VARCHAR(255),
    source_file VARCHAR(500),
    chunk_text TEXT,
    embedding vector(768),
    line_count INTEGER,
    start_line INTEGER,
    end_line INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index on embedding for similarity search
CREATE INDEX chunk_embeddings_embedding_idx
ON chunk_embeddings
USING hnsw (embedding vector_cosine_ops);

-- Create index on patient_name for filtering
CREATE INDEX chunk_embeddings_patient_name_idx
ON chunk_embeddings (patient_name);

-- Verify the table was created
SELECT
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE table_name = 'chunk_embeddings'
ORDER BY ordinal_position;
