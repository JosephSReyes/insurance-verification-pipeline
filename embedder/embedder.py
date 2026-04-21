"""
Core embedding logic for the Embedder.
"""
import logging
import time
from typing import Dict, Any, List
import requests
import psycopg


logger = logging.getLogger('embedder')


class Embedder:
    """Handles embedding generation and storage in PostgreSQL with pgvector."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Embedder with configuration.

        Args:
            config: Configuration dictionary with ollama and database settings
        """
        self.config = config
        self.ollama_url = f"{config['ollama']['base_url']}/api/embeddings"
        self.model = config['ollama']['model']
        self.timeout = config['ollama']['timeout']
        self.batch_size = config['embedding']['batch_size']
        self.max_retries = config['embedding']['max_retries']
        self.retry_delay = config['embedding']['retry_delay']

        self.db_config = config['database']
        self.table_name = self.db_config['table_name']
        self.vector_dim = self.db_config['vector_dimensions']

        self.conn = None
        self.embedding_count = 0

    def connect_db(self):
        """Establish connection to PostgreSQL database."""
        try:
            conninfo = (
                f"host={self.db_config['host']} "
                f"port={self.db_config['port']} "
                f"dbname={self.db_config['database']} "
                f"user={self.db_config['user']} "
                f"password={self.db_config['password']}"
            )
            self.conn = psycopg.connect(conninfo)
            logger.info("Connected to PostgreSQL database")
            self._ensure_table_exists()
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def _ensure_table_exists(self):
        """Create embeddings table compatible with PreParser output."""
        with self.conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {self.table_name} (
                    id SERIAL PRIMARY KEY,

                    -- PreParser core identifiers
                    document_id VARCHAR(255) NOT NULL,
                    source_identifier VARCHAR(500) NOT NULL,
                    chunk_id VARCHAR(255) NOT NULL UNIQUE,

                    -- Content
                    chunk_text TEXT NOT NULL,
                    embedding vector({self.vector_dim}),

                    -- Structural metadata
                    page_number INTEGER,
                    section_title VARCHAR(500),
                    content_type VARCHAR(100),

                    -- Temporal metadata
                    timestamp TIMESTAMP,

                    -- File metadata
                    file_type VARCHAR(50),
                    tags JSONB,
                    metadata JSONB,

                    -- Patient context (for grouping)
                    patient_name VARCHAR(255),
                    source_file VARCHAR(500),

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # Create index on embedding for similarity search
            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_embedding_idx
                ON {self.table_name}
                USING hnsw (embedding vector_cosine_ops);
            """)

            # Create indexes for filtering
            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_patient_name_idx
                ON {self.table_name} (patient_name);
            """)

            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_document_id_idx
                ON {self.table_name} (document_id);
            """)

            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_page_number_idx
                ON {self.table_name} (page_number);
            """)

            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_content_type_idx
                ON {self.table_name} (content_type);
            """)

            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_timestamp_idx
                ON {self.table_name} (timestamp);
            """)

            self.conn.commit()
            logger.info(f"Table '{self.table_name}' ready with pgvector support and PreParser schema")

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts using Ollama batching.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.ollama_url.replace('/api/embeddings', '/api/embed'),
                    json={
                        "model": self.model,
                        "input": texts
                    },
                    timeout=self.timeout * len(texts)  # Scale timeout with batch size
                )
                response.raise_for_status()
                embeddings = response.json()['embeddings']
                return embeddings

            except Exception as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"Embedding attempt {attempt + 1} failed: {e}. Retrying...")
                    time.sleep(self.retry_delay)
                else:
                    logger.error(f"Failed to generate embeddings after {self.max_retries} attempts: {e}")
                    raise

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text using Ollama.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        embeddings = self.generate_embeddings_batch([text])
        return embeddings[0]

    def store_embedding(self, chunk: Dict[str, Any], embedding: List[float],
                       patient_name: str, source_file: str):
        """
        Store PreParser chunk and its embedding in PostgreSQL.

        Args:
            chunk: PreParser chunk dictionary
            embedding: Embedding vector
            patient_name: Patient folder name
            source_file: Source file path (results.jsonl path)
        """
        import json

        # Extract chunk text (PreParser uses 'text' field, not 'lines')
        chunk_text = chunk.get('text', '')

        # Parse timestamp if present
        timestamp = chunk.get('timestamp')

        with self.conn.cursor() as cur:
            cur.execute(f"""
                INSERT INTO {self.table_name}
                (document_id, source_identifier, chunk_id, chunk_text, embedding,
                 page_number, section_title, content_type, timestamp,
                 file_type, tags, metadata, patient_name, source_file)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (chunk_id) DO UPDATE SET
                    chunk_text = EXCLUDED.chunk_text,
                    embedding = EXCLUDED.embedding,
                    page_number = EXCLUDED.page_number,
                    section_title = EXCLUDED.section_title,
                    content_type = EXCLUDED.content_type,
                    timestamp = EXCLUDED.timestamp,
                    file_type = EXCLUDED.file_type,
                    tags = EXCLUDED.tags,
                    metadata = EXCLUDED.metadata
            """, (
                chunk.get('document_id'),
                chunk.get('source_identifier'),
                chunk.get('chunk_id'),
                chunk_text,
                embedding,
                chunk.get('page_number'),
                chunk.get('section_title'),
                chunk.get('content_type'),
                timestamp,
                chunk.get('file_type'),
                json.dumps(chunk.get('tags', [])),
                json.dumps(chunk.get('metadata', {})),
                patient_name,
                source_file
            ))

        self.conn.commit()
        self.embedding_count += 1

    def process_chunks(self, chunks: List[Dict[str, Any]], patient_name: str,
                      source_file: str) -> int:
        """
        Process and embed a list of PreParser chunks using batching.

        Args:
            chunks: List of PreParser chunk dictionaries
            patient_name: Patient folder name
            source_file: Source file path

        Returns:
            Number of chunks processed
        """
        count = 0

        # Filter out empty chunks first
        valid_chunks = []
        for chunk in chunks:
            chunk_text = chunk.get('text', '')
            if chunk_text and chunk_text.strip():
                valid_chunks.append(chunk)
            else:
                logger.debug(f"Skipping empty chunk {chunk.get('chunk_id')}")

        total_chunks = len(valid_chunks)
        logger.info(f"Processing {total_chunks} chunks in batches of {self.batch_size}")

        # Process in batches
        for i in range(0, len(valid_chunks), self.batch_size):
            batch = valid_chunks[i:i + self.batch_size]
            batch_texts = [chunk.get('text', '') for chunk in batch]

            try:
                # Generate embeddings for entire batch
                logger.debug(f"Embedding batch {i//self.batch_size + 1} ({len(batch)} chunks)...")
                embeddings = self.generate_embeddings_batch(batch_texts)

                # Store each chunk with its embedding
                for chunk, embedding in zip(batch, embeddings):
                    try:
                        self.store_embedding(chunk, embedding, patient_name, source_file)
                        count += 1
                    except Exception as e:
                        logger.error(f"Failed to store chunk {chunk.get('chunk_id')}: {e}")
                        continue

                logger.info(f"  Processed {count}/{total_chunks} chunks")

            except Exception as e:
                logger.error(f"Failed to process batch starting at index {i}: {e}")
                # Fall back to processing individual chunks in this batch
                for chunk in batch:
                    try:
                        chunk_text = chunk.get('text', '')
                        embedding = self.generate_embedding(chunk_text)
                        self.store_embedding(chunk, embedding, patient_name, source_file)
                        count += 1
                    except Exception as e2:
                        logger.error(f"Failed to process chunk {chunk.get('chunk_id')}: {e2}")
                        continue

        return count

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
