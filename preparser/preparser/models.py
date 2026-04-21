"""Data models for PreParser."""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
import json


@dataclass
class ProcessedChunk:
    """Represents a chunk of processed content with metadata for RAG/semantic search."""

    # Core identifiers
    document_id: str  # Unique document identifier (typically filename without extension)
    source_identifier: str  # Original filename or URL
    chunk_id: str  # Unique identifier for this chunk

    # Content
    text: str  # The actual text content

    # Structural metadata
    page_number: Optional[int] = None  # Page number (for PDFs, Word docs)
    section_title: Optional[str] = None  # Section or heading title
    content_type: Optional[str] = None  # e.g., "text", "table", "code", "image_caption"

    # Temporal metadata
    timestamp: Optional[str] = None  # ISO format timestamp from filename or file metadata

    # Additional metadata
    file_type: Optional[str] = None  # File extension
    tags: List[str] = field(default_factory=list)  # Content classification tags
    metadata: Dict[str, Any] = field(default_factory=dict)  # Flexible additional metadata

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSONL serialization."""
        result = {
            "document_id": self.document_id,
            "source_identifier": self.source_identifier,
            "chunk_id": self.chunk_id,
            "text": self.text,
        }

        # Add optional fields only if they have values
        if self.page_number is not None:
            result["page_number"] = self.page_number
        if self.section_title is not None:
            result["section_title"] = self.section_title
        if self.content_type is not None:
            result["content_type"] = self.content_type
        if self.timestamp is not None:
            result["timestamp"] = self.timestamp
        if self.file_type is not None:
            result["file_type"] = self.file_type
        if self.tags:
            result["tags"] = self.tags

        # Merge additional metadata
        result.update(self.metadata)

        return result

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False)


@dataclass
class ProcessedFile:
    """Legacy model - kept for backwards compatibility. Use ProcessedChunk for new code."""

    filename: str
    file_type: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSONL serialization."""
        return {
            "filename": self.filename,
            "type": self.file_type,
            "text": self.text,
            **self.metadata
        }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False)


@dataclass
class FileError:
    """Represents an error that occurred while processing a file."""

    file_path: str
    error_message: str
    error_type: str = "ProcessingError"

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return {
            "file_path": self.file_path,
            "error_type": self.error_type,
            "error_message": self.error_message
        }


@dataclass
class ProcessingResult:
    """Summary of a complete processing run."""

    total_files: int = 0
    successful: int = 0
    failed: int = 0
    errors: List[FileError] = field(default_factory=list)
    output_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_files": self.total_files,
            "successful": self.successful,
            "failed": self.failed,
            "errors": [e.to_dict() for e in self.errors],
            "output_path": self.output_path
        }
