"""
CLI entry point for the Extractor.

Usage:
    # Process a single patient folder
    python main.py --patient-folder "C:\\Path\\To\\Patient\\Folder"

    # Process all patient folders in PreParser outputs directory
    python main.py --preparser-dir "C:\\Path\\To\\PreParser\\outputs"

    # Specify custom output directory
    python main.py --preparser-dir "C:\\Path\\To\\PreParser\\outputs" --output-dir "C:\\Path\\To\\Output"
"""
import argparse
import sys
from pathlib import Path

from extractor import Extractor
from utils import setup_logging, find_patient_folders


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Extract semantic meaning chunks from PreParser output',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--patient-folder',
        type=Path,
        help='Path to a single patient folder containing results.jsonl'
    )
    input_group.add_argument(
        '--preparser-dir',
        type=Path,
        help='Path to PreParser outputs directory (processes all patient folders)'
    )

    # Output options
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('outputs'),
        help='Output directory for extracted results (default: ./outputs)'
    )

    # Logging options
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Setup logging
    import logging as log_module
    log_level = log_module.DEBUG if args.verbose else log_module.INFO
    logger = setup_logging(log_level)

    # Initialize extractor
    extractor = Extractor(output_base_dir=args.output_dir)

    try:
        if args.patient_folder:
            # Process single patient folder
            patient_folder = args.patient_folder.resolve()

            if not patient_folder.exists():
                logger.error(f"Patient folder not found: {patient_folder}")
                return 1

            if not (patient_folder / 'results.jsonl').exists():
                logger.error(f"results.jsonl not found in {patient_folder}")
                return 1

            count = extractor.process_patient_folder(patient_folder)
            logger.info(f"Extraction complete: {count} chunks extracted")

        else:
            # Process all patient folders in PreParser directory
            preparser_dir = args.preparser_dir.resolve()

            if not preparser_dir.exists():
                logger.error(f"PreParser directory not found: {preparser_dir}")
                return 1

            patient_folders = find_patient_folders(preparser_dir)

            if not patient_folders:
                logger.warning(f"No patient folders found in {preparser_dir}")
                return 0

            logger.info(f"Found {len(patient_folders)} patient folders to process")

            results = extractor.process_batch(patient_folders)

            # Summary
            total_chunks = sum(results.values())
            successful = sum(1 for count in results.values() if count > 0)

            logger.info(f"\n{'='*60}")
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total patients: {len(patient_folders)}")
            logger.info(f"  Successfully processed: {successful}")
            logger.info(f"  Total chunks extracted: {total_chunks}")
            logger.info(f"{'='*60}")

        return 0

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
