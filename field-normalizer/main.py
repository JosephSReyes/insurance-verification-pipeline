"""
CLI entry point for the FieldNormalizer.

Usage:
    # Normalize a single extractor_results.jsonl file
    python main.py --input "C:\\Path\\To\\extractor_results.jsonl"

    # Process all patient folders in Extractor outputs directory
    python main.py --extractor-dir "C:\\Path\\To\\Extractor\\outputs"

    # Specify custom output directory
    python main.py --input "C:\\...\\extractor_results.jsonl" --output-dir "C:\\Path\\To\\Output"
"""
import argparse
import sys
from pathlib import Path
import logging

from normalizer import FieldNormalizer
from utils import setup_logging, read_jsonl, write_jsonl


def find_extractor_output_folders(extractor_dir: Path) -> list[Path]:
    """
    Find all patient folders in Extractor outputs directory.

    Args:
        extractor_dir: Path to Extractor outputs directory

    Returns:
        List of patient folder paths containing extractor_results.jsonl
    """
    patient_folders = []

    for folder in extractor_dir.iterdir():
        if folder.is_dir():
            results_file = folder / 'extractor_results.jsonl'
            if results_file.exists():
                patient_folders.append(folder)

    return sorted(patient_folders)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Normalize extracted field names (syntactic cleanup only)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--input',
        type=Path,
        help='Path to a single extractor_results.jsonl file'
    )
    input_group.add_argument(
        '--extractor-dir',
        type=Path,
        help='Path to Extractor outputs directory (processes all patient folders)'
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
    normalizer = FieldNormalizer()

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
            output_file = output_dir / 'field_normalizer_results.jsonl'

            logger.info(f"Processing: {input_file}")

            # Read, normalize, write
            entries = read_jsonl(input_file)
            normalized_entries = (normalizer.normalize_entry(entry) for entry in entries)
            count = write_jsonl(output_file, normalized_entries)

            logger.info(f"Normalized {count} field entries -> {output_file}")

        else:
            # Process all patient folders in Extractor directory
            extractor_dir = args.extractor_dir.resolve()

            if not extractor_dir.exists():
                logger.error(f"Extractor directory not found: {extractor_dir}")
                return 1

            patient_folders = find_extractor_output_folders(extractor_dir)

            if not patient_folders:
                logger.warning(f"No patient folders with extractor_results.jsonl found in {extractor_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            # Process each patient folder
            results = []
            for patient_folder in patient_folders:
                patient_name = patient_folder.name
                input_file = patient_folder / 'extractor_results.jsonl'
                output_dir = args.output_dir / patient_name
                output_file = output_dir / 'field_normalizer_results.jsonl'

                logger.info(f"Processing: {patient_name}")

                try:
                    entries = read_jsonl(input_file)
                    normalized_entries = (normalizer.normalize_entry(entry) for entry in entries)
                    count = write_jsonl(output_file, normalized_entries)

                    logger.info(f"  Normalized {count} field entries")
                    results.append({'patient': patient_name, 'count': count})

                except Exception as e:
                    logger.error(f"  Failed to process {patient_name}: {e}", exc_info=args.verbose)

            # Summary
            total_entries = sum(r['count'] for r in results)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {len(results)}")
            logger.info(f"  Total field entries normalized: {total_entries}")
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
