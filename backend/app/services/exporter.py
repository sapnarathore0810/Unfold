"""JSON, CSV and Excel export generation."""

import csv
import io
import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from openpyxl import Workbook


def safe_export_value(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith(("=", "@")):
            return "'" + value
        if stripped.startswith("+"):
            return "'" + value
        if stripped.startswith("-") and not re.fullmatch(r"-?(?:\d+(?:,\d{3})*(?:\.\d+)?|\d*\.\d+)", stripped):
            return "'" + value
    return value


def _xlsx_value(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if re.fullmatch(r"-?(?:\d+(?:,\d{3})*(?:\.\d+)?|\d*\.\d+)", stripped):
            try:
                return Decimal(stripped.replace(",", ""))
            except InvalidOperation:
                pass
    return safe_export_value(value)


def build_json_export(records: list[dict[str, Any]]) -> bytes:
    return json.dumps(records, ensure_ascii=False, indent=2).encode("utf-8")


def build_csv_export(records: list[dict[str, Any]]) -> bytes:
    output = io.StringIO()
    fieldnames = ["filename", "document_type", "review_status", "line_items_json"]
    for record in records:
        for key in record.get("extracted_fields", {}):
            if key != "source_method" and key not in fieldnames:
                fieldnames.append(key)
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for record in records:
        row = {
            "filename": safe_export_value(record.get("filename")),
            "document_type": safe_export_value(record.get("document_type")),
            "review_status": safe_export_value(record.get("review_status")),
            "line_items_json": json.dumps(record.get("line_items", []), ensure_ascii=False),
        }
        for key, value in record.get("extracted_fields", {}).items():
            if key != "source_method":
                row[key] = safe_export_value(value)
        writer.writerow(row)
    return output.getvalue().encode("utf-8-sig")


def build_xlsx_export(records: list[dict[str, Any]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Documents"
    headers = ["filename", "document_type", "review_status"]
    for record in records:
        for key in record.get("extracted_fields", {}):
            if key != "source_method" and key not in headers:
                headers.append(key)
    sheet.append(headers)
    for record in records:
        row = [_xlsx_value(record.get(key)) for key in headers[:3]]
        fields = record.get("extracted_fields", {})
        row.extend(_xlsx_value(fields.get(key)) for key in headers[3:])
        sheet.append(row)
    for column_cells in sheet.columns:
        length = min(max(len(str(cell.value or "")) for cell in column_cells) + 2, 60)
        sheet.column_dimensions[column_cells[0].column_letter].width = length
    line_sheet = workbook.create_sheet("Line Items")
    line_headers = ["filename", "description", "quantity", "unit_price", "amount",
                    "tax_rate", "source_page", "source_evidence"]
    line_sheet.append(line_headers)
    for record in records:
        for item in record.get("line_items", []):
            line_sheet.append([
                record.get("filename"),
                safe_export_value(item.get("description")),
                _xlsx_value(item.get("quantity")),
                _xlsx_value(item.get("unit_price")),
                _xlsx_value(item.get("amount")),
                _xlsx_value(item.get("tax_rate")),
                item.get("source_page"),
                safe_export_value(item.get("source_evidence")),
            ])
    for column_cells in line_sheet.columns:
        length = min(max(len(str(cell.value or "")) for cell in column_cells) + 2, 60)
        line_sheet.column_dimensions[column_cells[0].column_letter].width = length
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
