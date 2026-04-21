"""Parallel processing wrapper for file processing."""

import logging
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, List, Any, Dict
from tqdm import tqdm

from .config import ParallelConfig
from .models import ProcessingResult

logger = logging.getLogger(__name__)


class ParallelProcessor:
    """
    Wrapper for parallel file processing with accurate progress tracking.

    Supports both ProcessPoolExecutor (for CPU-bound tasks like OCR/PDF)
    and ThreadPoolExecutor (for I/O-bound tasks).

    Key features:
    - Accurate tqdm progress updates (one update per completed file)
    - Error isolation (one file failure doesn't stop processing)
    - Configurable worker count
    - Graceful fallback to sequential processing on errors
    """

    def __init__(self, config: ParallelConfig):
        """
        Initialize parallel processor.

        Args:
            config: ParallelConfig object
        """
        self.config = config

    def process_files(
        self,
        files: List[Path],
        process_func: Callable[[Path], Dict[str, Any]],
        desc: str = "Processing files"
    ) -> List[Dict[str, Any]]:
        """
        Process files in parallel with progress tracking.

        Args:
            files: List of file paths to process
            process_func: Function that processes a single file
                         Should return dict with keys: 'success', 'result', 'error'
            desc: Description for progress bar

        Returns:
            List of processing results (one per file)
        """
        if not self.config.enabled or len(files) <= 1:
            # Sequential processing
            return self._process_sequential(files, process_func, desc)

        # Parallel processing
        try:
            return self._process_parallel(files, process_func, desc)
        except Exception as e:
            logger.warning(
                f"Parallel processing failed ({e}), falling back to sequential"
            )
            return self._process_sequential(files, process_func, desc)

    def _process_sequential(
        self,
        files: List[Path],
        process_func: Callable[[Path], Dict[str, Any]],
        desc: str
    ) -> List[Dict[str, Any]]:
        """
        Process files sequentially with progress tracking.

        Args:
            files: List of file paths
            process_func: Processing function
            desc: Progress bar description

        Returns:
            List of results
        """
        results: List[Dict[str, Any]] = []

        with tqdm(total=len(files), desc=desc, unit="file") as pbar:
            for file_path in files:
                result = process_func(file_path)
                results.append(result)
                pbar.update(1)

        return results

    def _process_parallel(
        self,
        files: List[Path],
        process_func: Callable[[Path], Dict[str, Any]],
        desc: str
    ) -> List[Dict[str, Any]]:
        """
        Process files in parallel with progress tracking.

        Uses futures pattern to ensure accurate progress updates
        (one update per completed file, not per submitted task).

        Args:
            files: List of file paths
            process_func: Processing function
            desc: Progress bar description

        Returns:
            List of results in original file order
        """
        num_workers = self.config.get_num_workers()

        # Choose executor type
        if self.config.use_processes:
            ExecutorClass = ProcessPoolExecutor
        else:
            ExecutorClass = ThreadPoolExecutor

        # Map to preserve order: future -> original index
        future_to_index: Dict[Any, int] = {}
        results_by_index: Dict[int, Dict[str, Any]] = {}

        with ExecutorClass(max_workers=num_workers) as executor:
            # Submit all tasks
            for index, file_path in enumerate(files):
                future = executor.submit(process_func, file_path)
                future_to_index[future] = index

            # Process completed futures with progress tracking
            with tqdm(total=len(files), desc=desc, unit="file") as pbar:
                for future in as_completed(future_to_index):
                    index = future_to_index[future]

                    try:
                        result = future.result()
                        results_by_index[index] = result
                    except Exception as e:
                        # Store error result
                        results_by_index[index] = {
                            'success': False,
                            'result': None,
                            'error': str(e)
                        }
                        logger.error(f"Error in parallel task: {e}")

                    # Update progress for each completed file
                    pbar.update(1)

        # Return results in original order
        return [results_by_index[i] for i in range(len(files))]


def _process_file_wrapper(
    file_path: Path,
    handler_registry: Dict[str, Any],
    cleanup_enabled: bool,
    cleanup_config: Any
) -> Dict[str, Any]:
    """
    Wrapper function for parallel file processing.

    This function is picklable and can be used with ProcessPoolExecutor.

    Args:
        file_path: Path to file
        handler_registry: Dictionary of handlers by extension
        cleanup_enabled: Whether to apply text cleanup
        cleanup_config: CleanupConfig object

    Returns:
        Dict with 'success', 'result', 'error' keys
    """
    from .handlers import get_handler
    from .cleanup import clean_text

    try:
        # Get handler
        handler = get_handler(file_path)
        if not handler:
            return {
                'success': False,
                'result': None,
                'error': f"No handler for {file_path.suffix}"
            }

        # Process file
        text = handler.process(file_path)

        # Apply cleanup if enabled
        if cleanup_enabled:
            text = clean_text(text, cleanup_config)

        return {
            'success': True,
            'result': text,
            'error': None
        }

    except Exception as e:
        return {
            'success': False,
            'result': None,
            'error': str(e)
        }
