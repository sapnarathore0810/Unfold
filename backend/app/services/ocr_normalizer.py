"""Conservative normalization of OCR text for structured extraction."""

import re
from datetime import datetime
from typing import Any


def strict_parse_date(value: str) -> bool:
    for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            datetime.strptime(value, date_format)
            return True
        except ValueError:
            continue
    return False


def normalize_structured_ocr_text(raw_text: str) -> dict[str, Any]:
    """Return normalized extraction text and review notes without changing raw evidence."""
    normalized = raw_text or ""
    warnings: list[str] = []

    date_candidate_pattern = re.compile(
        r"(?<!\d)\d{1,2}\s*[\/.-]\s*\d{1,2}(?:\s*\d)?\s*[\/.-]\s*\d{2,4}(?!\d)"
    )

    def repair_date(match: re.Match[str]) -> str:
        nonlocal warnings
        candidate = match.group(0)
        compact = re.sub(r"\s+", "", candidate)
        if compact == candidate:
            return candidate
        if strict_parse_date(compact):
            warnings.append(
                f"Whitespace normalized in OCR date candidate '{candidate}' "
                f"to '{compact}'."
            )
            return compact
        warnings.append(
            f"OCR date candidate '{candidate}' remains uncertain because "
            f"'{compact}' is not a valid calendar date."
        )
        return candidate

    normalized = date_candidate_pattern.sub(repair_date, normalized)

    identifier_pattern = re.compile(
        r"(?im)^(?P<label>\s*(?:invoice|invoice\s*(?:number|no\.?|#))\s*[:\-]?\s*)"
        r"(?P<identifier>[A-Za-z]{1,10}\s*-\s*\d+(?:\s+\d+)*)\s*$"
    )

    def repair_identifier(match: re.Match[str]) -> str:
        nonlocal warnings
        label = match.group("label")
        identifier = match.group("identifier")
        if not re.search(r"\s", identifier):
            return match.group(0)
        compact = re.sub(r"\s+", "", identifier)
        if re.fullmatch(r"[A-Za-z]{2,10}-\d+", compact):
            warnings.append(
                f"Whitespace normalized in invoice identifier '{identifier.strip()}' "
                f"to '{compact}' based on the invoice-number label."
            )
            return label + compact
        warnings.append(
            f"Invoice identifier '{identifier.strip()}' remains ambiguous "
            "and was not normalized."
        )
        return match.group(0)

    normalized = identifier_pattern.sub(repair_identifier, normalized)
    return {
        "normalized_text": normalized,
        "raw_text": raw_text or "",
        "normalization_warnings": warnings,
    }
