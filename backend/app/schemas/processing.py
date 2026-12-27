"""Processing metadata and page-level Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ProcessingMetadata(BaseModel):
    filename: str
    page_count: int
    overall_duration_seconds: float
    processing_status: str


class OCRBoundingBox(BaseModel):
    text: str
    left: int
    top: int
    width: int
    height: int
    confidence: float
    page_number: int


class OCRResult(BaseModel):
    text: str
    bounding_boxes: list[OCRBoundingBox]
    average_confidence: Optional[float] = None
    duration_seconds: float
    page_number: int


class PageProcessingResult(BaseModel):
    page_number: int
    text: str
    character_count: int
    processing_method: str
    ocr_may_be_required: bool
    ocr_confidence: Optional[float] = None
    bounding_boxes: list[OCRBoundingBox] = []
