"""
CLI entry point for the ValueNormalizer.

Usage:
    # Normalize a single field_normalizer_results.jsonl file
    python main.py --input "C:\\Path\\To\\field_normalizer_results.jsonl"

    # Process all patient folders in FieldNormalizer outputs directory
    python main.py --field-normalizer-dir "C:\\Path\\To\\FieldNormalizer\\outputs"

    # Specify custom output directory
    python main.py --input "C:\\...\\field_normalizer_results.jsonl" --output-dir "C:\\Path\\To\\Output"
"""
import argparse
import sys
from pathlib import Path
import logging

from normalizer import ValueNormalizer
from utils import setup_logging, read_jsonl, write_jsonl


def find_field_normalizer_output_folders(field_normalizer_dir: Path) -> list[Path]:
    """
    Find all patient folders in FieldNormalizer outputs directory.

    Args:
        field_normalizer_dir: Path to FieldNormalizer outputs directory

    Returns:
        List of patient folder paths containing field_normalizer_results.jsonl
    """
    patient_folders = []

    for folder in field_normalizer_dir.iterdir():
        if folder.is_dir():
            results_file = folder / 'field_normalizer_results.jsonl'
            if results_file.exists():
                patient_folders.append(folder)

    return sorted(patient_folders)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Normalize extracted field values (dates, phones, booleans, etc.)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--input',
        type=Path,
        help='Path to a single field_normalizer_results.jsonl file'
    )
    input_group.add_argument(
        '--field-normalizer-dir',
        type=Path,
        help='Path to FieldNormalizer outputs directory (processes all patient folders)'
    )

    # Output options
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('outputs'),
        help='Output directory for normalized results (default: ./outputs)'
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

    # Initialize normalizer
    normalizer = ValueNormalizer()

    try:
        if args.input:
            # Process single file
            input_file = args.input.resolve()

            if not input_file.exists():
                logger.error(f"Input file not found: {input_file}")
                return 1

            # Determine output file path
            patient_folder_name = input_file.parent.name
            output_dir = args.output_dir / patient_folder_name
            output_file = output_dir / 'value_normalizer_results.jsonl'

            logger.info(f"Processing: {input_file}")

            # Read, normalize, write
            entries = read_jsonl(input_file)
            normalized_entries = (normalizer.normalize_entry(entry) for entry in entries)
            count = write_jsonl(output_file, normalized_entries)

            logger.info(f"Normalized {count} value entries -> {output_file}")

        else:
            # Process all patient folders in FieldNormalizer directory
            field_normalizer_dir = args.field_normalizer_dir.resolve()

            if not field_normalizer_dir.exists():
                logger.error(f"FieldNormalizer directory not found: {field_normalizer_dir}")
                return 1

            patient_folders = find_field_normalizer_output_folders(field_normalizer_dir)

            if not patient_folders:
                logger.warning(f"No patient folders with field_normalizer_results.jsonl found in {field_normalizer_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            # Process each patient folder
            results = []
            for patient_folder in patient_folders:
                patient_name = patient_folder.name
                input_file = patient_folder / 'field_normalizer_results.jsonl'
                output_dir = args.output_dir / patient_name
                output_file = output_dir / 'value_normalizer_results.jsonl'

                logger.info(f"Processing: {patient_name}")

                try:
                    entries = read_jsonl(input_file)
                    normalized_entries = (normalizer.normalize_entry(entry) for entry in entries)
                    count = write_jsonl(output_file, normalized_entries)

                    logger.info(f"  Normalized {count} value entries")
                    results.append({'patient': patient_name, 'count': count})

                except Exception as e:
                    logger.error(f"  Failed to process {patient_name}: {e}", exc_info=args.verbose)

            # Summary
            total_entries = sum(r['count'] for r in results)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {len(results)}")
            logger.info(f"  Total value entries normalized: {total_entries}")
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
