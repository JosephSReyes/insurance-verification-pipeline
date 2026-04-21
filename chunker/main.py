"""
CLI entry point for the Chunker.

Usage:
    # Chunk a single simplifier_results.txt file
    python main.py --input "C:\\Path\\To\\simplifier_results.txt"

    # Process all patient folders in Simplifier outputs directory
    python main.py --simplifier-dir "C:\\Path\\To\\Simplifier\\outputs"

    # Specify custom output directory
    python main.py --input "C:\\...\\simplifier_results.txt" --output-dir "C:\\Path\\To\\Output"
"""
import argparse
import sys
from pathlib import Path
import logging

from chunker import Chunker
from markdown_chunker import MarkdownChunker
from utils import setup_logging, read_text_lines, write_jsonl


def find_simplifier_output_folders(simplifier_dir: Path) -> list[Path]:
    """
    Find all patient folders in Simplifier outputs directory.

    Args:
        simplifier_dir: Path to Simplifier outputs directory

    Returns:
        List of patient folder paths containing simplifier_results.txt
    """
    patient_folders = []

    for folder in simplifier_dir.iterdir():
        if folder.is_dir():
            results_file = folder / 'simplifier_results.txt'
            if results_file.exists():
                patient_folders.append(folder)

    return sorted(patient_folders)


def process_single_file(chunker: Chunker, input_file: Path, output_file: Path) -> int:
    """
    Process a single input file and return count of chunks created.

    Args:
        chunker: Chunker instance
        input_file: Path to input text file
        output_file: Path to output JSONL file

    Returns:
        Number of chunks written
    """
    lines = read_text_lines(input_file)
    chunks = chunker.chunk_lines(lines)
    return write_jsonl(output_file, chunks)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Chunk simplified field-value entries or markdown documents into semantic groups',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--input',
        type=Path,
        help='Path to a single simplifier_results.txt file (OLD FLOW)'
    )
    input_group.add_argument(
        '--markdown-dir',
        type=Path,
        help='Path to markdown directory from PreParser (NEW FLOW)'
    )
    input_group.add_argument(
        '--simplifier-dir',
        type=Path,
        help='Path to Simplifier outputs directory (processes all patient folders)'
    )

    # Output options
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('outputs'),
        help='Output directory for chunked results (default: ./outputs)'
    )

    # Chunking options
    parser.add_argument(
        '--max-chunk-size',
        type=int,
        default=500,
        help='Maximum lines per chunk for OLD FLOW (default: 500)'
    )

    # Chunking options for NEW FLOW (markdown)
    parser.add_argument(
        '--chunk-size',
        type=int,
        default=1000,
        help='Target chunk size in characters for NEW FLOW markdown (default: 1000)'
    )

    parser.add_argument(
        '--chunk-overlap',
        type=int,
        default=200,
        help='Chunk overlap in characters for NEW FLOW markdown (default: 200)'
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

    try:
        if args.markdown_dir:
            # ============ NEW FLOW: Process markdown directory ============
            markdown_dir = args.markdown_dir.resolve()

            if not markdown_dir.exists():
                logger.error(f"Markdown directory not found: {markdown_dir}")
                return 1

            if not markdown_dir.is_dir():
                logger.error(f"Path is not a directory: {markdown_dir}")
                return 1

            # Determine output file path
            patient_folder_name = markdown_dir.parent.name
            output_dir = args.output_dir / patient_folder_name
            output_file = output_dir / 'chunker_results.jsonl'

            logger.info(f"Processing markdown directory: {markdown_dir}")
            logger.info(f"Chunk size: {args.chunk_size} chars, Overlap: {args.chunk_overlap} chars")

            # Initialize markdown chunker
            md_chunker = MarkdownChunker(
                chunk_size=args.chunk_size,
                chunk_overlap=args.chunk_overlap
            )

            # Process markdown directory
            chunks = md_chunker.chunk_markdown_directory(markdown_dir, patient_folder_name)
            count = write_jsonl(output_file, chunks)

            logger.info(f"Created {count} semantic chunks from markdown files -> {output_file}")

        elif args.input:
            # ============ OLD FLOW: Process single file ============
            # Initialize chunker
            chunker = Chunker(max_chunk_size=args.max_chunk_size)

            input_file = args.input.resolve()

            if not input_file.exists():
                logger.error(f"Input file not found: {input_file}")
                return 1

            if not input_file.is_file():
                logger.error(f"Path is not a file: {input_file}")
                return 1

            # Determine output file path
            patient_folder_name = input_file.parent.name
            output_dir = args.output_dir / patient_folder_name
            output_file = output_dir / 'chunker_results.jsonl'

            logger.info(f"Processing: {input_file}")

            # Process file
            count = process_single_file(chunker, input_file, output_file)

            logger.info(f"Created {count} chunks -> {output_file}")

        else:
            # ============ OLD FLOW: Process all patient folders in Simplifier directory ============
            # Initialize chunker
            chunker = Chunker(max_chunk_size=args.max_chunk_size)

            simplifier_dir = args.simplifier_dir.resolve()

            if not simplifier_dir.exists():
                logger.error(f"Simplifier directory not found: {simplifier_dir}")
                return 1

            if not simplifier_dir.is_dir():
                logger.error(f"Path is not a directory: {simplifier_dir}")
                return 1

            patient_folders = find_simplifier_output_folders(simplifier_dir)

            if not patient_folders:
                logger.warning(f"No patient folders with simplifier_results.txt found in {simplifier_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            # Process each patient folder
            results = []
            for patient_folder in patient_folders:
                patient_name = patient_folder.name
                input_file = patient_folder / 'simplifier_results.txt'
                output_dir = args.output_dir / patient_name
                output_file = output_dir / 'chunker_results.jsonl'

                logger.info(f"Processing: {patient_name}")

                try:
                    # Reset chunk counter for each file
                    chunker.chunk_counter = 0
                    count = process_single_file(chunker, input_file, output_file)

                    logger.info(f"  Created {count} chunks")
                    results.append({'patient': patient_name, 'count': count})

                except Exception as e:
                    logger.error(f"  Failed to process {patient_name}: {e}", exc_info=args.verbose)

            # Summary
            total_chunks = sum(r['count'] for r in results)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {len(results)}")
            logger.info(f"  Total chunks created: {total_chunks}")
            logger.info(f"{'='*60}")

        return 0

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
