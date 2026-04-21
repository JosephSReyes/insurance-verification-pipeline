"""
CLI entry point for the Simplifier.

Usage:
    # Simplify a single value_normalizer_results.jsonl file
    python main.py --input "C:\\Path\\To\\value_normalizer_results.jsonl"

    # Process all patient folders in ValueNormalizer outputs directory
    python main.py --value-normalizer-dir "C:\\Path\\To\\ValueNormalizer\\outputs"

    # Specify custom output directory
    python main.py --input "C:\\...\\value_normalizer_results.jsonl" --output-dir "C:\\Path\\To\\Output"
"""
import argparse
import sys
from pathlib import Path
import logging

from normalizer import Simplifier
from utils import setup_logging, read_jsonl, write_text_lines


def find_value_normalizer_output_folders(value_normalizer_dir: Path) -> list[Path]:
    """
    Find all patient folders in ValueNormalizer outputs directory.

    Args:
        value_normalizer_dir: Path to ValueNormalizer outputs directory

    Returns:
        List of patient folder paths containing value_normalizer_results.jsonl
    """
    patient_folders = []

    for folder in value_normalizer_dir.iterdir():
        if folder.is_dir():
            results_file = folder / 'value_normalizer_results.jsonl'
            if results_file.exists():
                patient_folders.append(folder)

    return sorted(patient_folders)


def process_single_file(simplifier: Simplifier, input_file: Path, output_file: Path) -> int:
    """
    Process a single input file and return count of simplified entries.

    Args:
        simplifier: Simplifier instance
        input_file: Path to input JSONL file
        output_file: Path to output text file

    Returns:
        Number of entries written
    """
    entries = read_jsonl(input_file)
    simplified_lines = (simplifier.simplify_entry(entry) for entry in entries)
    filtered_lines = (line for line in simplified_lines if line is not None)
    return write_text_lines(output_file, filtered_lines)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Simplify normalized field-value entries to simple text format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--input',
        type=Path,
        help='Path to a single value_normalizer_results.jsonl file'
    )
    input_group.add_argument(
        '--value-normalizer-dir',
        type=Path,
        help='Path to ValueNormalizer outputs directory (processes all patient folders)'
    )

    # Output options
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('outputs'),
        help='Output directory for simplified results (default: ./outputs)'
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

    # Initialize simplifier
    simplifier = Simplifier()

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

            # Determine output file path
            patient_folder_name = input_file.parent.name
            output_dir = args.output_dir / patient_folder_name
            output_file = output_dir / 'simplifier_results.txt'

            logger.info(f"Processing: {input_file}")

            # Process file
            count = process_single_file(simplifier, input_file, output_file)

            logger.info(f"Simplified {count} entries -> {output_file}")

        else:
            # Process all patient folders in ValueNormalizer directory
            value_normalizer_dir = args.value_normalizer_dir.resolve()

            if not value_normalizer_dir.exists():
                logger.error(f"ValueNormalizer directory not found: {value_normalizer_dir}")
                return 1

            if not value_normalizer_dir.is_dir():
                logger.error(f"Path is not a directory: {value_normalizer_dir}")
                return 1

            patient_folders = find_value_normalizer_output_folders(value_normalizer_dir)

            if not patient_folders:
                logger.warning(f"No patient folders with value_normalizer_results.jsonl found in {value_normalizer_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            # Process each patient folder
            results = []
            for patient_folder in patient_folders:
                patient_name = patient_folder.name
                input_file = patient_folder / 'value_normalizer_results.jsonl'
                output_dir = args.output_dir / patient_name
                output_file = output_dir / 'simplifier_results.txt'

                logger.info(f"Processing: {patient_name}")

                try:
                    count = process_single_file(simplifier, input_file, output_file)

                    logger.info(f"  Simplified {count} entries")
                    results.append({'patient': patient_name, 'count': count})

                except Exception as e:
                    logger.error(f"  Failed to process {patient_name}: {e}", exc_info=args.verbose)

            # Summary
            total_entries = sum(r['count'] for r in results)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {len(results)}")
            logger.info(f"  Total entries simplified: {total_entries}")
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
