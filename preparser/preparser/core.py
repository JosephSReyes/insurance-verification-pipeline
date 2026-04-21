"""Core processing orchestration."""

import logging
from pathlib import Path
from typing import Optional

from tqdm import tqdm

from .config import PreParserConfig
from .cleanup import clean_text
from .handlers import get_handler, get_supported_extensions
from .models import ProcessedFile, FileError, ProcessingResult
from .writer import OutputWriter
from .utils import discover_files, extract_patient_folder_name, get_file_size_mb
from .parallel import ParallelProcessor

try:
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PipelineOptions
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
    DOCLING_AVAILABLE = True
except ImportError:
    DOCLING_AVAILABLE = False


def _process_file_worker(file_path: Path):
    """
    Worker function for processing a single file with Docling.

    Must be at module level to be picklable for ProcessPoolExecutor.
    Each process gets its own DocumentConverter instance with GPU access.

    Args:
        file_path: Path to file to process

    Returns:
        Tuple of (success, file_path, markdown_content, error)
    """
    try:
        # Each process gets its own DocumentConverter instance
        converter = DocumentConverter()

        # Special handling for JSON files - use custom converter
        if file_path.suffix.lower() == '.json':
            handler = get_handler(file_path)
            markdown_content = handler.process(file_path)
        else:
            # Use Docling for all other file types
            conversion_result = converter.convert(str(file_path))
            markdown_content = conversion_result.document.export_to_markdown()

        return (True, file_path, markdown_content, None)

    except Exception as e:
        return (False, file_path, None, str(e))


class FileProcessor:
    """
    Main orchestrator for processing files.

    Coordinates file discovery, handler routing, processing,
    error handling, and output writing.

    Supports:
    - Sequential and parallel processing
    - Text cleanup for OCR/PDF artifacts
    - Configurable handlers via PreParserConfig
    """

    def __init__(
        self,
        config: Optional[PreParserConfig] = None,
        logger: Optional[logging.Logger] = None,
        file_size_warning_mb: float = 50.0
    ):
        """
        Initialize file processor.

        Args:
            config: PreParserConfig object (default: PreParserConfig.default())
            logger: Logger instance (creates default if None)
            file_size_warning_mb: File size threshold for warnings (default: 50MB)
        """
        self.config = config or PreParserConfig.default()
        self.logger = logger or logging.getLogger(__name__)
        self.file_size_warning_mb = file_size_warning_mb

    def process_folder(
        self,
        input_dir: str | Path,
        output_dir: str | Path,
        recursive: bool = True
    ) -> ProcessingResult:
        """
        Process all supported files in a folder.

        Args:
            input_dir: Input directory containing files to process
            output_dir: Output directory for results
            recursive: Process subdirectories recursively (default: True)

        Returns:
            ProcessingResult with statistics and errors

        Raises:
            ValueError: If input directory doesn't exist
        """
        input_path = Path(input_dir).resolve()
        output_path = Path(output_dir).resolve()

        self.logger.info(f"Processing folder: {input_path}")
        self.logger.info(f"Output directory: {output_path}")

        # Extract patient folder name and create output subdirectory
        patient_folder = extract_patient_folder_name(input_path)
        patient_output_dir = output_path / patient_folder
        self.logger.info(f"Patient folder: {patient_folder}")

        # Initialize output writer
        writer = OutputWriter(
            output_dir=patient_output_dir,
            write_jsonl=self.config.write_jsonl,
            write_txt=self.config.write_txt,
            write_markdown=self.config.write_markdown,
            jsonl_filename=self.config.jsonl_filename
        )

        # Discover files
        if self.config.use_docling:
            # When using Docling, process all file types
            files = list(input_path.rglob('*') if recursive else input_path.glob('*'))
            files = [f for f in files if f.is_file()]
            self.logger.info(f"Using Docling for document conversion")
        else:
            supported_exts = get_supported_extensions()
            self.logger.info(f"Supported extensions: {supported_exts}")
            files = list(discover_files(
                directory=input_path,
                extensions=supported_exts,
                recursive=recursive
            ))

        self.logger.info(f"Found {len(files)} files to process")

        # Process files with progress bar
        result = ProcessingResult(
            total_files=len(files),
            output_path=str(patient_output_dir)
        )

        # Choose processing mode based on config
        if self.config.use_docling:
            # Use Docling for processing
            if not DOCLING_AVAILABLE:
                raise ImportError(
                    "Docling is not installed. Please install it with: pip install docling"
                )
            self._process_with_docling(files, writer, result)
        elif self.config.parallel.enabled and len(files) > 1:
            self.logger.info(
                f"Using parallel processing with {self.config.parallel.get_num_workers()} workers"
            )
            self._process_parallel(files, writer, result)
        else:
            self._process_sequential(files, writer, result)

        # Log summary
        self.logger.info(
            f"Processing complete: {result.successful} successful, "
            f"{result.failed} failed out of {result.total_files} total"
        )

        if result.errors:
            self.logger.warning(f"Errors occurred in {len(result.errors)} files")

        return result

    def _process_sequential(
        self,
        files: list[Path],
        writer: OutputWriter,
        result: ProcessingResult
    ) -> None:
        """
        Process files sequentially with progress tracking.

        Args:
            files: List of file paths to process
            writer: Output writer instance
            result: Processing result to update
        """
        with tqdm(total=len(files), desc="Processing files", unit="file") as pbar:
            for file_path in files:
                try:
                    self._process_single_file(file_path, writer, result)
                except Exception as e:
                    self.logger.error(f"Unexpected error processing {file_path}: {e}")
                    result.errors.append(FileError(
                        file_path=str(file_path),
                        error_message=str(e),
                        error_type=type(e).__name__
                    ))
                    result.failed += 1
                finally:
                    pbar.update(1)

    def _process_parallel(
        self,
        files: list[Path],
        writer: OutputWriter,
        result: ProcessingResult
    ) -> None:
        """
        Process files in parallel with progress tracking.

        Args:
            files: List of file paths to process
            writer: Output writer instance
            result: Processing result to update
        """
        processor = ParallelProcessor(self.config.parallel)

        # Define processing function for a single file
        def process_file_task(file_path: Path) -> dict:
            """Process single file and return result dict."""
            try:
                # Check file size and warn if large
                file_size = get_file_size_mb(file_path)
                if file_size > self.file_size_warning_mb:
                    self.logger.warning(
                        f"Large file detected ({file_size:.1f}MB): {file_path.name}"
                    )

                # Get handler
                handler = get_handler(file_path)
                if not handler:
                    return {
                        'success': False,
                        'file_path': file_path,
                        'error': 'Unsupported file type',
                        'error_type': 'UnsupportedFileType'
                    }

                # Process file to chunks
                chunks = handler.process_to_chunks(file_path)

                # Apply cleanup if enabled
                if self.config.cleanup.enabled:
                    for chunk in chunks:
                        chunk.text = clean_text(chunk.text, self.config.cleanup)

                # Add file size to metadata
                for chunk in chunks:
                    chunk.metadata["file_size_mb"] = round(file_size, 2)

                return {
                    'success': True,
                    'file_path': file_path,
                    'chunks': chunks
                }

            except Exception as e:
                return {
                    'success': False,
                    'file_path': file_path,
                    'error': str(e),
                    'error_type': type(e).__name__
                }

        # Process files in parallel
        results = processor.process_files(files, process_file_task, desc="Processing files")

        # Write results and update statistics
        for file_result in results:
            if file_result['success']:
                # Write all chunks for this file
                for chunk in file_result['chunks']:
                    writer.write(chunk)
                result.successful += 1
                self.logger.debug(f"Successfully processed: {file_result['file_path'].name} ({len(file_result['chunks'])} chunks)")
            else:
                result.errors.append(FileError(
                    file_path=str(file_result['file_path']),
                    error_message=file_result['error'],
                    error_type=file_result['error_type']
                ))
                result.failed += 1
                self.logger.error(
                    f"Failed to process {file_result['file_path'].name}: {file_result['error']}"
                )

    def _process_single_file(
        self,
        file_path: Path,
        writer: OutputWriter,
        result: ProcessingResult
    ) -> None:
        """
        Process a single file.

        Args:
            file_path: Path to file
            writer: Output writer instance
            result: Processing result to update

        Updates result with success/failure status and errors.
        """
        # Check file size and warn if large
        file_size = get_file_size_mb(file_path)
        if file_size > self.file_size_warning_mb:
            self.logger.warning(
                f"Large file detected ({file_size:.1f}MB): {file_path.name}"
            )

        # Get appropriate handler
        handler = get_handler(file_path)

        if not handler:
            self.logger.warning(f"No handler for file: {file_path}")
            result.errors.append(FileError(
                file_path=str(file_path),
                error_message="Unsupported file type",
                error_type="UnsupportedFileType"
            ))
            result.failed += 1
            return

        # Process file
        try:
            # Process file to chunks
            chunks = handler.process_to_chunks(file_path)

            # Apply cleanup if enabled
            if self.config.cleanup.enabled:
                for chunk in chunks:
                    chunk.text = clean_text(chunk.text, self.config.cleanup)

            # Add file size to metadata
            for chunk in chunks:
                chunk.metadata["file_size_mb"] = round(file_size, 2)

            # Write all chunks
            for chunk in chunks:
                writer.write(chunk)

            result.successful += 1
            self.logger.debug(f"Successfully processed: {file_path.name} ({len(chunks)} chunks)")

        except Exception as e:
            self.logger.error(f"Failed to process {file_path.name}: {e}")
            result.errors.append(FileError(
                file_path=str(file_path),
                error_message=str(e),
                error_type=type(e).__name__
            ))
            result.failed += 1

    def _process_with_docling(
        self,
        files: list[Path],
        writer: OutputWriter,
        result: ProcessingResult
    ) -> None:
        """
        Process files using Docling document converter with parallel processing.

        Uses ProcessPoolExecutor to bypass Python GIL for true parallel CPU processing
        of PDF parsing and file I/O, with GPU acceleration for OCR/layout/tables.

        Args:
            files: List of file paths to process
            writer: Output writer instance
            result: Processing result to update
        """
        from concurrent.futures import ProcessPoolExecutor, as_completed

        # Use 4 workers to balance CPU/GPU/RAM (8 workers exhausts RAM)
        max_workers = 4

        # Process files in parallel with progress bar
        with tqdm(total=len(files), desc="Processing files with Docling (CPU+GPU parallel)", unit="file") as pbar:
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                # Submit all tasks
                future_to_file = {executor.submit(_process_file_worker, f): f for f in files}

                # Process completed tasks
                for future in as_completed(future_to_file):
                    success, file_path, markdown_content, error = future.result()

                    if success:
                        # Write in main process to avoid pickling issues
                        writer.write_markdown_from_docling(markdown_content, file_path)
                        result.successful += 1
                        self.logger.debug(f"Successfully converted: {file_path.name}")
                    else:
                        result.errors.append(FileError(
                            file_path=str(file_path),
                            error_message=str(error),
                            error_type=type(error).__name__
                        ))
                        result.failed += 1
                        self.logger.error(f"Failed to process {file_path.name}: {error}")

                    pbar.update(1)
