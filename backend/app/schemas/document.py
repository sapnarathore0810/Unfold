"""Document classification and extraction Pydantic schemas."""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DocumentClassification(StrictBaseModel):
    document_type: str
    score: float
    matching_evidence: list[str]
    explanation: str


class InvoiceExtraction(StrictBaseModel):
    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None
    gst_number: Optional[str] = None
    discount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    source_method: Optional[str] = None


class ReceiptExtraction(StrictBaseModel):
    merchant_name: Optional[str] = None
    receipt_number: Optional[str] = None
    transaction_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    source_method: Optional[str] = None


class GeneralDocumentExtraction(StrictBaseModel):
    full_text: str
    metadata: dict = {}
    source_method: str = "full-text retention"
