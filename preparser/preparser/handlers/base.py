"""Base handler interface for file processors."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Set, List, TYPE_CHECKING

if TYPE_CHECKING:
    from ..models import ProcessedChunk


class BaseHandler(ABC):
    """
    Abstract base class for file handlers.

    Each handler implements processing logic for a specific file type.
    """

    SUPPORTED_EXTENSIONS: Set[str] = set()

    def can_handle(self, file_path: Path) -> bool:
        """
        Check if this handler can process the given file.

        Args:
            file_path: Path to the file

        Returns:
            True if this handler supports the file type
        """
        return file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS

    @abstractmethod
    def process(self, file_path: Path) -> str:
        """
        Process the file and extract text content.

        Args:
            file_path: Path to the file to process

        Returns:
            Extracted text content as a string

        Raises:
            Exception: If processing fails
        """
        pass

    def process_to_chunks(self, file_path: Path) -> List["ProcessedChunk"]:
        """
        Process the file and return structured chunks with metadata.

        Default implementation creates a single chunk. Override for page/section-level chunking.

        Args:
            file_path: Path to the file to process

        Returns:
            List of ProcessedChunk objects

        Raises:
            Exception: If processing fails
        """
        from ..models import ProcessedChunk
        from ..utils import extract_document_metadata, generate_chunk_id

        # Extract metadata from filename
        doc_metadata = extract_document_metadata(file_path)

        # Process file using legacy method
        text = self.process(file_path)

        # Create single chunk
        chunk = ProcessedChunk(
            document_id=doc_metadata["document_id"],
            source_identifier=doc_metadata["source_identifier"],
            chunk_id=generate_chunk_id(doc_metadata["document_id"], chunk_index=0),
            text=text,
            file_type=doc_metadata.get("file_type"),
            timestamp=doc_metadata.get("timestamp"),
            content_type="text",
            metadata={
                "full_path": str(file_path)
            }
        )

        return [chunk]

    def validate_file(self, file_path: Path) -> None:
        """
        Validate that the file exists and is readable.

        Args:
            file_path: Path to validate

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If path is not a file
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {file_path}")
