"""Rule-based field extraction for invoice, receipt and general documents."""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any


CURRENCY_SYMBOLS = {"₹": "INR", "Rs": "INR", "$": "USD", "€": "EUR", "£": "GBP"}
CURRENCY_CODES = {"INR", "USD", "EUR", "GBP"}


def normalize_amount(value: str) -> Decimal | None:
    if not value:
        return None
    cleaned = value.strip().replace(" ", "").replace("₹", "").replace("Rs.", "").replace("Rs", "")
    cleaned = cleaned.replace(",", "")
    cleaned = re.sub(r"^[A-Z]{3}", "", cleaned, flags=re.I)
    cleaned = re.sub(r"[^\d.\-]", "", cleaned)
    if not cleaned or cleaned.count(".") > 1:
        return None
    try:
        amount = Decimal(cleaned)
        return amount if amount.is_finite() else None
    except InvalidOperation:
        return None


def normalize_indian_amount(value: str) -> Decimal | None:
    cleaned = value.strip()
    if "," not in cleaned:
        return normalize_amount(cleaned)
    # Repeated/comma removal supports both Indian 1,25,000 and 1,250.00 forms.
    return normalize_amount(cleaned)


def identify_currency(text: str) -> str | None:
    upper = text.upper()
    for code in CURRENCY_CODES:
        if re.search(rf"\b{code}\b", upper):
            return code
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            return code
    return None


def parse_date(value: str) -> str | None:
    cleaned = value.strip()
    for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d",
                        "%m/%d/%Y", "%B %d, %Y", "%d %B %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(cleaned, date_format).date().isoformat()
        except ValueError:
            continue
    return None


def _field_value(text: str, labels: tuple[str, ...]) -> str | None:
    for line in text.splitlines():
        for label in sorted(labels, key=len, reverse=True):
            match = re.match(
                rf"^\s*{re.escape(label)}\b\s*(?:no\.?|number|#)?\s*[:\-#]?\s*(.+?)\s*$",
                line, re.I,
            )
            if match:
                value = match.group(1).strip()
                return value or None
    return None


def _amount_value(text: str, labels: tuple[str, ...]) -> tuple[Decimal | None, str | None]:
    amount_pattern = (
        r"[₹$€£]?\s*(?:Rs\.?\s*)?(?:INR|USD|EUR|GBP)?\s*"
        r"[+-]?\d[\d,\s]*(?:\.\d+)?"
    )
    for line in text.splitlines():
        for label in sorted(labels, key=len, reverse=True):
            match = re.match(
                rf"^\s*{re.escape(label)}\b\s*(?:[:\-#]\s*)?(?P<amount>{amount_pattern})\s*$",
                line,
                re.I,
            )
            if match:
                original = match.group("amount").strip()
                return normalize_indian_amount(original), original
    return None, None


def _invoice_total_value(text: str) -> tuple[Decimal | None, str | None]:
    """Extract a final invoice total without treating outstanding amounts as totals."""
    final_total_labels = (
        "Grand Total",
        "Invoice Total",
        "Total Amount",
        "Amount Payable",
        "Total",
    )
    return _amount_value(text, final_total_labels)


def extract_invoice(text: str) -> dict[str, Any]:
    return {
        "invoice_number": _field_value(text, ("invoice number", "invoice no", "invoice #", "invoice")),
        "vendor_name": _field_value(text, ("vendor", "seller", "from", "bill from")),
        "invoice_date": parse_date(_field_value(text, ("invoice date", "date")) or ""),
        "due_date": parse_date(_field_value(text, ("due date", "payment due")) or ""),
        "currency": identify_currency(text),
        "subtotal": _amount_value(text, ("subtotal", "sub total", "total before tax"))[0],
        "tax_amount": _amount_value(text, ("tax", "gst", "vat"))[0],
        "gst_number": _field_value(text, ("gstin", "gst number", "gst no")),
        "discount": _amount_value(text, ("discount", "adjustment"))[0],
        "total_amount": _invoice_total_value(text)[0],
        "source_method": "regex and contextual keyword matching",
    }


def extract_receipt(text: str) -> dict[str, Any]:
    return {
        "merchant_name": _field_value(text, ("merchant", "store", "sold by")),
        "receipt_number": _field_value(text, ("receipt number", "receipt no", "receipt #")),
        "transaction_date": parse_date(_field_value(text, ("transaction date", "date")) or ""),
        "currency": identify_currency(text),
        "subtotal": _amount_value(text, ("subtotal", "sub total"))[0],
        "tax_amount": _amount_value(text, ("tax", "gst", "vat"))[0],
        "total_amount": _amount_value(text, ("grand total", "total amount", "amount paid", "total"))[0],
        "source_method": "regex and contextual keyword matching",
    }


def extract_general(text: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"full_text": text, "metadata": metadata or {}, "source_method": "full-text retention"}


def extract_document(document_type: str, text: str) -> dict[str, Any]:
    if document_type == "Invoice":
        return extract_invoice(text)
    if document_type == "Receipt":
        return extract_receipt(text)
    return extract_general(text)
