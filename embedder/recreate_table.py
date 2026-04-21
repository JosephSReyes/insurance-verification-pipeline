"""
Script to recreate the chunk_embeddings table with new vector dimensions.
This is needed when switching from mxbai-embed-large (1024-dim) to nomic-embed-text (768-dim).
"""
import psycopg
import yaml

def main():
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    db_config = config['database']
    table_name = db_config['table_name']
    vector_dim = db_config['vector_dimensions']

    print(f"Recreating table '{table_name}' with {vector_dim}-dimensional vectors...")
    print("WARNING: This will delete all existing embeddings!")

    response = input("Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Aborted.")
        return

    # Connect to database
    conninfo = (
        f"host={db_config['host']} "
        f"port={db_config['port']} "
        f"dbname={db_config['database']} "
        f"user={db_config['user']} "
        f"password={db_config['password']}"
    )

    try:
        conn = psycopg.connect(conninfo)
        with conn.cursor() as cur:
            # Drop existing table
            print(f"Dropping table '{table_name}'...")
            cur.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE")

            # Create new table
            print(f"Creating table '{table_name}' with {vector_dim}-dimensional vectors...")
            cur.execute(f"""
                CREATE TABLE {table_name} (
                    id SERIAL PRIMARY KEY,
                    chunk_id INTEGER NOT NULL,
                    chunk_type VARCHAR(100),
                    entity_id VARCHAR(255),
                    patient_name VARCHAR(255),
                    source_file VARCHAR(500),
                    chunk_text TEXT,
                    embedding vector({vector_dim}),
                    line_count INTEGER,
                    start_line INTEGER,
                    end_line INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create indexes
            print("Creating indexes...")
            cur.execute(f"""
                CREATE INDEX {table_name}_embedding_idx
                ON {table_name}
                USING hnsw (embedding vector_cosine_ops)
            """)

            cur.execute(f"""
                CREATE INDEX {table_name}_patient_name_idx
                ON {table_name} (patient_name)
            """)

            conn.commit()
            print(f"✓ Table '{table_name}' successfully recreated with {vector_dim}-dimensional vectors!")

    except Exception as e:
        print(f"Error: {e}")
        return
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    main()
