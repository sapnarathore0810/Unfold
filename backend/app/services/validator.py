"""Data validation and processing-status assignment."""

from datetime import date
from decimal import Decimal
from typing import Any


def _valid_date(value: str | None) -> bool:
    if not value:
        return True
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def validate_document(document_type: str, fields: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if document_type == "Invoice":
        if not fields.get("invoice_number"):
            warnings.append("Invoice number is missing.")
        if not fields.get("vendor_name"):
            warnings.append("Vendor name is missing.")
        if not fields.get("invoice_date"):
            warnings.append("Invoice date is missing.")
        if not _valid_date(fields.get("invoice_date")):
            errors.append("Invoice date is invalid.")
        if not _valid_date(fields.get("due_date")):
            errors.append("Due date is invalid.")
        subtotal = fields.get("subtotal")
        tax = fields.get("tax_amount")
        discount = fields.get("discount")
        total = fields.get("total_amount")
        for name, amount in (("Subtotal", subtotal), ("Tax", tax),
                             ("Discount", discount), ("Total", total)):
            if amount is not None and amount < 0:
                errors.append(f"{name} amount is negative.")
        if subtotal is not None and tax is not None and total is not None:
            expected = subtotal + tax
            if discount is not None:
                expected -= discount
            if abs(expected - total) > Decimal("0.01"):
                warnings.append(
                    "Subtotal, tax, discount and total do not reconcile; extracted values were not corrected."
                )
    elif document_type == "Receipt":
        if not fields.get("merchant_name"):
            warnings.append("Merchant name is missing.")
        if not _valid_date(fields.get("transaction_date")):
            errors.append("Transaction date is invalid.")
        for name in ("subtotal", "tax_amount", "total_amount"):
            amount = fields.get(name)
            if amount is not None and amount < 0:
                errors.append(f"{name} amount is negative.")
    if errors:
        status = "failed"
    elif warnings:
        status = "needs_review"
    else:
        status = "processed"
    return {
        "is_valid": not errors,
        "warnings": warnings,
        "errors": errors,
        "status": status,
    }
