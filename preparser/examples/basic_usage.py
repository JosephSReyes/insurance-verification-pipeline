"""
Basic usage examples for PreParser.

This script demonstrates how to use the PreParser library to process
insurance files and extract text for LLM consumption.
"""

import sys
from pathlib import Path

# Add parent directory to path to import preparser
sys.path.insert(0, str(Path(__file__).parent.parent))

from preparser import process_folder


def example_basic():
    """Basic example: Process a patient folder."""
    print("=" * 60)
    print("Example 1: Basic Usage")
    print("=" * 60)

    result = process_folder(
        input_dir=r"C:\path\to\downloads\JANE_DOE_TESTINS_FB_2025-01-01_00-00-00",
        output_dir=r"C:\path\to\preparser\outputs"
    )

    print(f"\nResults:")
    print(f"  Total files: {result['total_files']}")
    print(f"  Successful: {result['successful']}")
    print(f"  Failed: {result['failed']}")
    print(f"  Output: {result['output_path']}")

    if result['errors']:
        print(f"\nErrors ({len(result['errors'])}):")
        for error in result['errors'][:5]:  # Show first 5 errors
            print(f"  - {error['file_path']}: {error['error_message']}")


def example_with_txt_files():
    """Example: Enable individual .txt file output for debugging."""
    print("\n" + "=" * 60)
    print("Example 2: With Individual Text Files")
    print("=" * 60)

    result = process_folder(
        input_dir=r"C:\path\to\downloads\JANE_DOE_TESTINS_FB_2025-01-01_00-00-00",
        output_dir=r"C:\path\to\preparser\outputs",
        write_txt=True  # Enable individual .txt files
    )

    print(f"\nResults:")
    print(f"  Successful: {result['successful']}")
    print(f"  Output: {result['output_path']}")
    print(f"  Note: Individual .txt files written to: {result['output_path']}\\txt_files\\")


def example_custom_output():
    """Example: Custom output directory."""
    print("\n" + "=" * 60)
    print("Example 3: Custom Output Directory")
    print("=" * 60)

    result = process_folder(
        input_dir=r"C:\path\to\downloads\JANE_DOE_TESTINS_FB_2025-01-01_00-00-00",
        output_dir=r"C:\path\to\parsed_data",
        write_jsonl=True,
        recursive=True
    )

    print(f"\nResults:")
    print(f"  Output: {result['output_path']}")
    print(f"  JSONL file: {result['output_path']}\\results.jsonl")


if __name__ == "__main__":
    # Run examples
    try:
        example_basic()
        # Uncomment to run additional examples:
        # example_with_txt_files()
        # example_custom_output()

    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()
