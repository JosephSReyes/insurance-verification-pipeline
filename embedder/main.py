"""
CLI entry point for the Embedder.

Usage:
    # Embed a single results.jsonl file from PreParser
    python main.py --input "C:\\Path\\To\\results.jsonl"

    # Process markdown chunks from PreParser markdown directory
    python main.py --markdown-dir "C:\\Path\\To\\PreParser\\outputs\\PATIENT_NAME\\markdown"

    # Process all patient folders in PreParser outputs directory
    python main.py --preparser-dir "C:\\Path\\To\\PreParser\\outputs"

    # Specify custom config file
    python main.py --input "C:\\...\\results.jsonl" --config "custom_config.yaml"
"""
import argparse
import sys
from pathlib import Path
import logging

from embedder import Embedder
from utils import setup_logging, load_config, read_jsonl


def find_preparser_output_folders(preparser_dir: Path) -> list[Path]:
    """
    Find all patient folders in PreParser outputs directory.

    Args:
        preparser_dir: Path to PreParser outputs directory

    Returns:
        List of patient folder paths containing results.jsonl
    """
    patient_folders = []

    for folder in preparser_dir.iterdir():
        if folder.is_dir():
            results_file = folder / 'results.jsonl'
            if results_file.exists():
                patient_folders.append(folder)

    return sorted(patient_folders)


def read_markdown_chunks(markdown_dir: Path) -> list[dict]:
    """
    Read all markdown files from a directory and convert to chunk format.

    Args:
        markdown_dir: Path to directory containing markdown chunk files

    Returns:
        List of chunk dictionaries compatible with Embedder
    """
    chunks = []

    # Find all .md files
    md_files = sorted(markdown_dir.glob('*.md'))

    for md_file in md_files:
        try:
            # Read markdown content
            chunk_text = md_file.read_text(encoding='utf-8')

            # Extract metadata from filename
            # Format: FILENAME_chunk_N.md or FILENAME.md
            filename_stem = md_file.stem

            # Determine if it's a chunked file
            if '_chunk_' in filename_stem:
                parts = filename_stem.rsplit('_chunk_', 1)
                document_name = parts[0]
                chunk_index = int(parts[1])
                chunk_id = f"{document_name}_chunk_{chunk_index}"
            else:
                document_name = filename_stem
                chunk_index = 0
                chunk_id = document_name

            # Create chunk dictionary
            chunk = {
                'chunk_id': chunk_id,
                'text': chunk_text,
                'document_id': document_name,
                'source_identifier': str(md_file),
                'file_type': 'markdown',
                'content_type': 'document',
                'metadata': {
                    'original_filename': md_file.name,
                    'chunk_index': chunk_index
                }
            }

            chunks.append(chunk)

        except Exception as e:
            logging.getLogger('embedder').warning(f"Failed to read {md_file.name}: {e}")
            continue

    return chunks


def process_markdown_directory(embedder, markdown_dir: Path) -> int:
    """
    Process all markdown chunks from a directory.

    Args:
        embedder: Embedder instance
        markdown_dir: Path to markdown directory

    Returns:
        Number of chunks embedded
    """
    # Extract patient name from parent directory
    patient_name = markdown_dir.parent.name
    source_file = str(markdown_dir)

    # Read all markdown chunks
    chunks = read_markdown_chunks(markdown_dir)

    # Process chunks
    count = embedder.process_chunks(chunks, patient_name, source_file)

    return count


def process_single_file(embedder: Embedder, input_file: Path) -> int:
    """
    Process a single input file and return count of chunks embedded.

    Args:
        embedder: Embedder instance
        input_file: Path to input JSONL file

    Returns:
        Number of chunks embedded
    """
    patient_name = input_file.parent.name
    source_file = str(input_file)

    # Read all chunks
    chunks = list(read_jsonl(input_file))

    # Process chunks
    count = embedder.process_chunks(chunks, patient_name, source_file)

    return count


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Embed chunked data and store in PostgreSQL with pgvector',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--input',
        type=Path,
        help='Path to a single results.jsonl file from PreParser'
    )
    input_group.add_argument(
        '--markdown-dir',
        type=Path,
        help='Path to markdown directory containing .md chunk files from PreParser+Docling'
    )
    input_group.add_argument(
        '--preparser-dir',
        type=Path,
        help='Path to PreParser outputs directory (processes all patient folders)'
    )

    # Config options
    parser.add_argument(
        '--config',
        type=Path,
        default=Path('config.yaml'),
        help='Path to config file (default: ./config.yaml)'
    )

    # Logging options
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logger = setup_logging(log_level)

    # Load configuration
    try:
        config = load_config(args.config)
        logger.info(f"Loaded configuration from {args.config}")
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return 1

    # Initialize embedder
    try:
        embedder = Embedder(config)
        embedder.connect_db()
    except Exception as e:
        logger.error(f"Failed to initialize embedder: {e}")
        return 1

    try:
        if args.input:
            # Process single file
            input_file = args.input.resolve()

            if not input_file.exists():
                logger.error(f"Input file not found: {input_file}")
                return 1

            if not input_file.is_file():
                logger.error(f"Path is not a file: {input_file}")
                return 1

            logger.info(f"Processing: {input_file}")

            # Process file
            count = process_single_file(embedder, input_file)

            logger.info(f"Embedded {count} chunks into PostgreSQL")

        elif args.markdown_dir:
            # Process markdown directory
            markdown_dir = args.markdown_dir.resolve()

            if not markdown_dir.exists():
                logger.error(f"Markdown directory not found: {markdown_dir}")
                return 1

            if not markdown_dir.is_dir():
                logger.error(f"Path is not a directory: {markdown_dir}")
                return 1

            logger.info(f"Processing markdown chunks from: {markdown_dir}")

            # Process markdown directory
            count = process_markdown_directory(embedder, markdown_dir)

            logger.info(f"Embedded {count} chunks into PostgreSQL")

        else:
            # Process all patient folders in PreParser directory
            preparser_dir = args.preparser_dir.resolve()

            if not preparser_dir.exists():
                logger.error(f"PreParser directory not found: {preparser_dir}")
                return 1

            if not preparser_dir.is_dir():
                logger.error(f"Path is not a directory: {preparser_dir}")
                return 1

            patient_folders = find_preparser_output_folders(preparser_dir)

            if not patient_folders:
                logger.warning(f"No patient folders with results.jsonl found in {preparser_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            # Process each patient folder
            results = []
            for patient_folder in patient_folders:
                patient_name = patient_folder.name
                input_file = patient_folder / 'results.jsonl'

                logger.info(f"Processing: {patient_name}")

                try:
                    count = process_single_file(embedder, input_file)

                    logger.info(f"  Embedded {count} chunks")
                    results.append({'patient': patient_name, 'count': count})

                except Exception as e:
                    logger.error(f"  Failed to process {patient_name}: {e}", exc_info=args.verbose)

            # Summary
            total_chunks = sum(r['count'] for r in results)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {len(results)}")
            logger.info(f"  Total chunks embedded: {total_chunks}")
            logger.info(f"{'='*60}")

        return 0

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1
    finally:
        embedder.close()


if __name__ == '__main__':
    sys.exit(main())
