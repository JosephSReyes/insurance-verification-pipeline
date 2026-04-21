"""
CLI entry point for the PreParser.

Usage:
    # Process a single patient folder
    python main.py --input-dir "C:\\Path\\To\\PortalAutomation\\downloads\\PATIENT_FOLDER"

    # Specify custom output directory
    python main.py --input-dir "C:\\Path\\To\\Patient\\Folder" --output-dir "C:\\Path\\To\\Output"

    # Enable verbose logging
    python main.py --input-dir "C:\\Path\\To\\Patient\\Folder" --verbose

    # Write individual text files for debugging
    python main.py --input-dir "C:\\Path\\To\\Patient\\Folder" --write-txt
"""
import argparse
import sys
import logging
from pathlib import Path

from preparser import process_folder, PreParserConfig


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Extract and structure text content from insurance files for LLM consumption',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options
    parser.add_argument(
        '--input-dir',
        type=Path,
        required=True,
        help='Input directory containing patient files (e.g., PortalAutomation/downloads/PATIENT_FOLDER)'
    )

    # Output options
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('outputs'),
        help='Output directory for processed results (default: ./outputs)'
    )

    # Processing options
    parser.add_argument(
        '--write-txt',
        action='store_true',
        help='Write individual .txt files for each processed file (for debugging)'
    )

    parser.add_argument(
        '--docling',
        action='store_true',
        help='Use Docling for document parsing and output to Markdown format'
    )

    parser.add_argument(
        '--parallel',
        action='store_true',
        help='Enable parallel processing for faster throughput'
    )

    parser.add_argument(
        '--workers',
        type=int,
        default=None,
        help='Number of parallel workers (default: cpu_count - 1)'
    )

    # Logging options
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging (DEBUG level)'
    )

    parser.add_argument(
        '--log-file',
        type=Path,
        help='Write logs to file'
    )

    args = parser.parse_args()

    # Validate input directory exists
    if not args.input_dir.exists():
        print(f"Error: Input directory does not exist: {args.input_dir}", file=sys.stderr)
        return 1

    if not args.input_dir.is_dir():
        print(f"Error: Input path is not a directory: {args.input_dir}", file=sys.stderr)
        return 1

    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            *([] if args.log_file is None else [logging.FileHandler(args.log_file)])
        ]
    )

    # Configure PreParser
    if args.docling:
        # Use Docling for parsing and Markdown output
        config = PreParserConfig.with_docling()
        # Update write_txt if needed
        if args.write_txt:
            config.write_txt = True
    elif args.parallel:
        config = PreParserConfig.with_parallel(num_workers=args.workers)
        # Update write_txt if needed
        if args.write_txt:
            config.write_txt = True
    else:
        config = PreParserConfig(
            write_txt=args.write_txt
        )

    # Process the folder
    try:
        print(f"Processing: {args.input_dir}")
        print(f"Output to: {args.output_dir}")
        print("-" * 60)

        result = process_folder(
            input_dir=str(args.input_dir),
            output_dir=str(args.output_dir),
            config=config,
            log_level=log_level,
            log_file=str(args.log_file) if args.log_file else None
        )

        print("-" * 60)
        print("Processing complete!")
        print(f"  Total files: {result['total_files']}")
        print(f"  Successful: {result['successful']}")
        print(f"  Failed: {result['failed']}")
        print(f"  Output: {result['output_path']}")

        if result['errors']:
            print(f"\nErrors occurred in {len(result['errors'])} files:")
            for error in result['errors'][:5]:  # Show first 5 errors
                print(f"  - {error['file_path']}: {error['error_message']}")

            if len(result['errors']) > 5:
                print(f"  ... and {len(result['errors']) - 5} more errors")

        # Exit with error code if any files failed
        return 0 if result['failed'] == 0 else 1

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
