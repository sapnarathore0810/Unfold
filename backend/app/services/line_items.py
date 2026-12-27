"""Conservative invoice line-item extraction from reconstructed text/word rows."""

import re
from decimal import Decimal, InvalidOperation
from typing import Any

import pymupdf


HEADERS = ("description", "item", "product", "quantity", "qty", "rate",
           "unit price", "amount", "total")


def normalize_amount(value: str) -> Decimal | None:
    cleaned = value.replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "").strip()
    cleaned = re.sub(r"^[A-Z]{3}", "", cleaned, flags=re.I)
    try:
        amount = Decimal(cleaned)
        return amount if amount.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def reconstruct_rows(text: str, boxes: list[dict[str, Any]] | None = None) -> list[str]:
    if boxes:
        ordered = sorted(boxes, key=lambda b: (b["top"], b["left"]))
        rows: list[list[dict[str, Any]]] = []
        for box in ordered:
            if not rows or abs(box["top"] - rows[-1][-1]["top"]) > max(8, box["height"] * 0.6):
                rows.append([box])
            else:
                rows[-1].append(box)
        return [" ".join(b["text"] for b in sorted(row, key=lambda b: b["left"])) for row in rows]
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def extract_line_items(text: str, boxes: list[dict[str, Any]] | None = None,
                       page_number: int = 1) -> dict[str, Any]:
    rows = reconstruct_rows(text, boxes)
    header_index = None
    header_row = ""
    for index, row in enumerate(rows):
        lower = row.lower()
        matches = sum(re.search(rf"\b{re.escape(header)}\b", lower) is not None
                      for header in HEADERS)
        if matches >= 2:
            header_index = index
            header_row = row
            break
    if header_index is None:
        return {"items": [], "explanation": "No reliable invoice table header was detected."}

    items = []
    amount_pattern = r"(?:₹|\$|€|£)?\s*(?:Rs\.?\s*)?(?:INR|USD|EUR|GBP)?\s*[0-9][0-9,.]*"
    numeric_pattern = re.compile(rf"(?:{amount_pattern})", re.I)
    for row in rows[header_index + 1:]:
        lower = row.lower()
        if re.search(r"\b(subtotal|tax|gst|vat|grand total|total|discount|balance)\b", lower):
            continue
        values = numeric_pattern.findall(row)
        if not values or len(values) < 1:
            continue
        description = re.sub(amount_pattern, "", row, flags=re.I).strip(" -|")
        if not description:
            continue
        amount = normalize_amount(values[-1])
        quantity = None
        unit_price = None
        quantity_match = re.search(r"\b(\d+(?:\.\d+)?)\s*[xX]\s*", row)
        if quantity_match:
            quantity = Decimal(quantity_match.group(1))
        if len(values) >= 2:
            unit_price = normalize_amount(values[-2])
        items.append({
            "description": description,
            "quantity": str(quantity) if quantity is not None else None,
            "unit_price": str(unit_price) if unit_price is not None else None,
            "amount": str(amount) if amount is not None else None,
            "tax_rate": None,
            "source_page": page_number,
            "source_evidence": row,
            "extraction_method": "header and spatial row heuristic",
        })
    return {
        "items": items,
        "explanation": "No reliable product rows detected." if not items else "Detected using conservative table heuristics.",
        "header_evidence": header_row,
    }


def extract_pdf_line_items(pdf_path: str, multipage: bool = True) -> dict[str, Any]:
    """Extract invoice rows by PyMuPDF word coordinates for digital PDFs."""
    all_items: list[dict[str, Any]] = []
    header_evidence: list[str] = []
    try:
        with pymupdf.open(pdf_path) as document:
            for page_index in range(document.page_count):
                page = document.load_page(page_index)
                words = page.get_text("words")
                if not words:
                    continue
                page_items, evidence = _extract_positioned_page(words, page_index + 1)
                all_items.extend(page_items)
                if evidence:
                    header_evidence.append(evidence)
    except Exception as exc:
        return {"items": [], "explanation": f"PDF table coordinate extraction failed: {exc}",
                "header_evidence": header_evidence}
    if not all_items and not header_evidence:
        return {"items": [], "explanation": "No reliable invoice table header was detected.",
                "header_evidence": [], "complete_table": False}
    if not all_items:
        return {"items": [], "explanation": "No reliable product rows detected.",
                "header_evidence": header_evidence, "complete_table": False}
    return {"items": all_items, "explanation": "Detected using PyMuPDF word coordinates.",
            "header_evidence": header_evidence, "complete_table": False}


def extract_ocr_line_items(boxes: list[dict[str, Any]], page_number: int = 1) -> dict[str, Any]:
    """Reconstruct invoice rows from Tesseract word boxes in OCR-input pixels."""
    if not boxes:
        return {"items": [], "explanation": "No OCR word boxes available.",
                "header_evidence": []}
    header_words = [b for b in boxes if str(b.get("text", "")).strip()]
    top_values = sorted({int(b["top"]) for b in header_words})
    header_band = None
    header_records = []
    for top in top_values:
        candidates = [b for b in header_words if abs(int(b["top"]) - top) <= 12]
        text = " ".join(str(b["text"]) for b in sorted(candidates, key=lambda b: b["left"])).lower()
        if ("description" in text or "item" in text or "product" in text) and \
           any(alias in text for alias in ("quantity", "qty", "unit", "price", "amount", "total")):
            header_band = top
            header_records = candidates
            break
    # Unit Price and Amount can sit a few pixels below the other header words.
    if header_band is not None:
        header_records = [b for b in header_words
                          if abs(int(b["top"]) - header_band) <= 18
                          and str(b["text"]).lower() not in {"invoice", "tax"}]
    if not header_records:
        return {"items": [], "explanation": "No reliable OCR table header was detected.",
                "header_evidence": []}

    header_records.sort(key=lambda b: b["left"])
    columns: dict[str, float] = {}
    index = 0
    while index < len(header_records):
        word = str(header_records[index]["text"]).lower().strip(":")
        if word == "unit" and index + 1 < len(header_records):
            next_word = str(header_records[index + 1]["text"]).lower().strip(":")
            if next_word == "price":
                columns["unit_price"] = float(header_records[index]["left"])
                index += 2
                continue
        canonical = {"description": "description", "item": "description", "product": "description",
                     "quantity": "quantity", "qty": "quantity", "rate": "unit_price",
                     "amount": "amount", "total": "amount"}.get(word)
        if canonical and canonical not in columns:
            columns[canonical] = float(header_records[index]["left"])
        index += 1
    if not {"description", "quantity", "amount"}.issubset(columns) or "unit_price" not in columns:
        return {"items": [], "explanation": "OCR table headers did not provide usable columns.",
                "header_evidence": [" ".join(str(b["text"]) for b in header_records)]}

    names = [name for name in ("description", "quantity", "unit_price", "amount") if name in columns]
    starts = [columns[name] for name in names]
    boundaries = [(starts[i] + starts[i + 1]) / 2 for i in range(len(starts) - 1)]

    def column_for(left: float) -> int:
        for index, boundary in enumerate(boundaries):
            if left < boundary:
                return index
        return len(names) - 1

    rows: list[list[dict[str, Any]]] = []
    row_top_limit = header_band + 18
    candidates = [b for b in boxes if int(b["top"]) > row_top_limit]
    for box in sorted(candidates, key=lambda b: (b["top"], b["left"])):
        if not rows or abs(int(box["top"]) - int(rows[-1][0]["top"])) > max(18, int(box["height"]) * 0.8):
            rows.append([box])
        else:
            rows[-1].append(box)

    items = []
    for row in rows:
        row.sort(key=lambda b: b["left"])
        text = " ".join(str(b["text"]) for b in row)
        if re.search(r"\b(subtotal|tax|gst|vat|grand total|discount|balance)\b", text.lower()):
            break
        grouped = {name: [] for name in names}
        for box in row:
            grouped[names[column_for(float(box["left"]))]].append(box)

        def joined(name: str) -> str:
            return " ".join(str(b["text"]) for b in sorted(grouped[name], key=lambda b: b["left"]))

        description = joined("description")
        quantity_text = joined("quantity")
        unit_text = joined("unit_price")
        amount_text = joined("amount")
        if not description or not amount_text:
            continue
        quantity_text = quantity_text.strip()
        if quantity_text in {"]", "[", "I", "l", "|"}:
            quantity_text = "1"
        quantity = normalize_amount(quantity_text)
        unit_price = normalize_amount(unit_text)
        amount = normalize_amount(amount_text)
        if amount is None:
            continue
        items.append({
            "description": description,
            "quantity": str(quantity) if quantity is not None else None,
            "unit_price": str(unit_price) if unit_price is not None else None,
            "amount": str(amount),
            "tax_rate": None,
            "source_page": page_number,
            "source_evidence": text,
            "extraction_method": "Tesseract spatial OCR boxes",
        })
    return {
        "items": items,
        "explanation": "Detected using Tesseract OCR word coordinates." if items else "No reliable OCR product rows detected.",
        "header_evidence": [" ".join(str(b["text"]) for b in header_records)],
    }


def _extract_positioned_page(words: list[tuple], page_number: int) -> tuple[list[dict[str, Any]], str]:
    alias_map = {
        "description": "description", "item": "description", "items": "description",
        "product": "description", "quantity": "quantity", "qty": "quantity",
        "rate": "unit_price", "unit": "unit_price", "price": "unit_price",
        "amount": "amount", "total": "amount",
    }
    canonical_starts: dict[str, float] = {}
    header_y: float | None = None
    header_evidence = ""
    for word_record in words:
        text = str(word_record[4]).strip().lower().strip(":")
        if text in ("unit", "price") or text in alias_map:
            pass
    # Find header rows containing at least description + one numeric alias.
    y_values = sorted({float(w[1]) for w in words})
    for y in y_values:
        row = [w for w in words if abs(float(w[1]) - y) <= 3]
        row_text = " ".join(str(w[4]) for w in sorted(row, key=lambda w: w[0])).lower()
        if ("description" in row_text or "item" in row_text or "product" in row_text) and \
           any(alias in row_text for alias in ("quantity", "qty", "unit price", "rate", "amount", "total")):
            header_y = y
            header_evidence = " ".join(str(w[4]) for w in sorted(row, key=lambda w: w[0]))
            break
    if header_y is None:
        return [], ""

    header_words = [w for w in words if abs(float(w[1]) - header_y) <= 4]
    header_words.sort(key=lambda w: w[0])
    canonical_words: dict[str, list[tuple]] = {}
    index = 0
    while index < len(header_words):
        text = str(header_words[index][4]).lower().strip(":")
        if text in ("unit", "description") and index + 1 < len(header_words):
            next_text = str(header_words[index + 1][4]).lower().strip(":")
            if text == "unit" and next_text == "price":
                canonical_words.setdefault("unit_price", []).append(header_words[index])
                canonical_words["unit_price"].append(header_words[index + 1])
                index += 2
                continue
        canonical = alias_map.get(text)
        if canonical:
            canonical_words.setdefault(canonical, []).append(header_words[index])
        index += 1
    for canonical in ("description", "quantity", "unit_price", "amount"):
        records = canonical_words.get(canonical)
        if records:
            canonical_starts[canonical] = min(float(r[0]) for r in records)
    required = {"description", "quantity", "amount"}
    if not required.issubset(canonical_starts) or "unit_price" not in canonical_starts:
        # Amount may use a "Total" alias already mapped above.
        if not required.issubset(canonical_starts):
            return [], ""

    canonical_order = [name for name in ("description", "quantity", "unit_price", "amount")
                       if name in canonical_starts]
    starts = [canonical_starts[name] for name in canonical_order]
    boundaries = [(starts[i] + starts[i + 1]) / 2 for i in range(len(starts) - 1)]

    def column_for(x: float) -> int:
        for index, boundary in enumerate(boundaries):
            if x < boundary:
                return index
        return len(canonical_order) - 1

    # Group subsequent words into rows.
    row_words = [w for w in words if float(w[1]) > header_y + 5]
    rows: list[list[tuple]] = []
    for word in sorted(row_words, key=lambda w: (w[1], w[0])):
        if not rows or abs(float(word[1]) - float(rows[-1][0][1])) > 5:
            rows.append([word])
        else:
            rows[-1].append(word)

    items = []
    for row in rows:
        row.sort(key=lambda w: w[0])
        row_text = " ".join(str(w[4]) for w in row)
        if re.search(r"\b(subtotal|tax|gst|vat|grand total|discount|total)\b",
                     row_text.lower()):
            break
        grouped: dict[int, list[str]] = {i: [] for i in range(len(canonical_order))}
        for word in row:
            grouped[column_for(float(word[0]))].append(str(word[4]))
        def name(index: int) -> str:
            return canonical_order[index]
        description = " ".join(grouped[canonical_order.index("description")] ).strip()
        quantity_text = " ".join(grouped[canonical_order.index("quantity")] ).strip()
        amount_text = " ".join(grouped[canonical_order.index("amount")] ).strip()
        unit_text = " ".join(grouped[canonical_order.index("unit_price")] ).strip() if "unit_price" in canonical_order else ""
        if not description or not amount_text:
            continue
        quantity = normalize_amount(quantity_text)
        unit_price = normalize_amount(unit_text)
        amount = normalize_amount(amount_text)
        if amount is None:
            continue
        items.append({
            "description": description,
            "quantity": str(quantity) if quantity is not None else None,
            "unit_price": str(unit_price) if unit_price is not None else None,
            "amount": str(amount),
            "tax_rate": None,
            "source_page": page_number,
            "source_evidence": row_text,
            "extraction_method": "PyMuPDF word coordinates",
        })
    return items, header_evidence
