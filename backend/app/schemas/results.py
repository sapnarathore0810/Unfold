"""Top-level document processing and validation schemas."""

from typing import Any, Optional

from pydantic import BaseModel

from .document import DocumentClassification
from .processing import ProcessingMetadata, PageProcessingResult


class ValidationResult(BaseModel):
    is_valid: bool
    warnings: list[str]
    errors: list[str]
    status: str


class DocumentProcessingResult(BaseModel):
    metadata: ProcessingMetadata
    combined_text: str
    pages: list[PageProcessingResult]
    classification: DocumentClassification
    extracted_fields: dict[str, Any]
    validation: ValidationResult
