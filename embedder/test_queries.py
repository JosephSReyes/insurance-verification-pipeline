"""
Test queries against the embedded data in PostgreSQL.
"""
import logging
import requests
import psycopg
from typing import List, Dict, Any
from utils import load_config, setup_logging
from pathlib import Path


logger = logging.getLogger('embedder')


class QueryTester:
    """Handles test queries against the embedded data."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize QueryTester with configuration.

        Args:
            config: Configuration dictionary with ollama and database settings
        """
        self.config = config
        self.ollama_url = f"{config['ollama']['base_url']}/api/embeddings"
        self.model = config['ollama']['model']
        self.timeout = config['ollama']['timeout']

        self.db_config = config['database']
        self.table_name = self.db_config['table_name']

        self.conn = None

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
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for query text using Ollama.

        Args:
            text: Query text to embed

        Returns:
            Embedding vector as list of floats
        """
        try:
            response = requests.post(
                self.ollama_url.replace('/api/embeddings', '/api/embed'),
                json={
                    "model": self.model,
                    "input": [text]
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            embeddings = response.json()['embeddings']
            return embeddings[0]
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise

    def search(self, query: str, top_k: int = 3, content_type_filter: str = None) -> List[Dict[str, Any]]:
        """
        Search for similar chunks using vector similarity.

        Args:
            query: Query text
            top_k: Number of top results to return
            content_type_filter: Optional content type to filter by (e.g., 'structured_data')

        Returns:
            List of matching chunks with similarity scores
        """
        # Generate query embedding
        logger.info(f"\nQuery: {query}")
        query_embedding = self.generate_embedding(query)

        # Build WHERE clause for content type filter
        where_clause = ""
        params = [query_embedding, query_embedding, top_k]
        if content_type_filter:
            where_clause = "WHERE content_type = %s"
            params = [query_embedding, content_type_filter, query_embedding, top_k]

        # Search for similar chunks
        with self.conn.cursor() as cur:
            if content_type_filter:
                cur.execute(f"""
                    SELECT
                        chunk_text,
                        patient_name,
                        page_number,
                        section_title,
                        content_type,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM {self.table_name}
                    WHERE content_type = %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (query_embedding, content_type_filter, query_embedding, top_k))
            else:
                cur.execute(f"""
                    SELECT
                        chunk_text,
                        patient_name,
                        page_number,
                        section_title,
                        content_type,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM {self.table_name}
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (query_embedding, query_embedding, top_k))

            results = []
            for row in cur.fetchall():
                results.append({
                    'chunk_text': row[0],
                    'patient_name': row[1],
                    'page_number': row[2],
                    'section_title': row[3],
                    'content_type': row[4],
                    'similarity': row[5]
                })

        return results

    def print_results(self, query: str, results: List[Dict[str, Any]]):
        """
        Pretty print search results.

        Args:
            query: The query that was executed
            results: List of results
        """
        print(f"\n{'='*80}")
        print(f"Query: {query}")
        print(f"{'='*80}\n")

        if not results:
            print("No results found.\n")
            return

        for i, result in enumerate(results, 1):
            print(f"Result {i}:")
            print(f"  Patient: {result['patient_name']}")
            print(f"  Similarity: {result['similarity']:.4f}")
            print(f"  Page: {result['page_number']}")
            print(f"  Section: {result['section_title']}")
            print(f"  Content Type: {result['content_type']}")
            print(f"  Text: {result['chunk_text'][:200]}..." if len(result['chunk_text']) > 200 else f"  Text: {result['chunk_text']}")
            print()

    def run_test_queries(self):
        """Run predefined test queries."""
        # Define test queries - provider-agnostic, no content type filtering
        test_queries = [
            "What is the patient's first name?",
            "What is the group name?",
            "What is the deductible?"
        ]

        for query in test_queries:
            try:
                # Return more results to increase chances of finding the right data
                results = self.search(query, top_k=10)
                self.print_results(query, results)
            except Exception as e:
                logger.error(f"Failed to execute query '{query}': {e}")
                print(f"\n{'='*80}")
                print(f"Query: {query}")
                print(f"{'='*80}")
                print(f"ERROR: {e}\n")

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


def main():
    """Main entry point for test queries."""
    # Setup logging
    logger = setup_logging(logging.INFO)

    # Load configuration
    config_path = Path('config.yaml')
    try:
        config = load_config(config_path)
        logger.info(f"Loaded configuration from {config_path}")
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return 1

    # Initialize query tester
    try:
        tester = QueryTester(config)
        tester.connect_db()
    except Exception as e:
        logger.error(f"Failed to initialize query tester: {e}")
        return 1

    try:
        # Run test queries
        tester.run_test_queries()
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1
    finally:
        tester.close()


if __name__ == '__main__':
    import sys
    sys.exit(main())
