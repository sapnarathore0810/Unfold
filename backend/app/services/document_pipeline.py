"""Integrated, reusable document processing pipeline."""

from decimal import Decimal
from pathlib import Path
import time
from typing import Any

from .classifier import classify_document
from .extractor import extract_document
from .image_processor import (
    ImageProcessingError,
    SUPPORTED_IMAGE_EXTENSIONS,
    load_image,
    preprocess_image,
    render_pdf_page,
)
from .ocr_engine import OcrUnavailableError, recognize_image
from .ocr_normalizer import normalize_structured_ocr_text
from .line_items import extract_line_items, extract_ocr_line_items, extract_pdf_line_items
from .pdf_processor import PdfProcessingError, process_pdf
from .validator import validate_document, validate_line_items


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def process_document(
    file_path: str | Path,
    max_upload_bytes: int = 25 * 1024 * 1024,
    max_pdf_pages: int = 100,
    max_image_dimension: int = 8000,
    max_image_pixels: int = 24_000_000,
    tesseract_path: str | None = None,
    ocr_timeout_seconds: int = 30,
    inspection_dir: str | Path | None = None,
    inspection_key: str | None = None,
) -> dict[str, Any]:
    """Process a PDF or supported image into a structured, JSON-safe result."""
    started = time.perf_counter()
    path = Path(file_path).expanduser()
    if not path.exists() or not path.is_file():
        raise PdfProcessingError(f"Document file does not exist: {path}")
    if path.stat().st_size > max_upload_bytes:
        raise PdfProcessingError("Document exceeds the configured upload size limit.")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pdf_result = process_pdf(path)
        if pdf_result["page_count"] > max_pdf_pages:
            raise PdfProcessingError("PDF exceeds the configured page-count limit.")
        page_results: list[dict[str, Any]] = []
        ocr_warning: list[str] = []

        for pdf_page in pdf_result["pages"]:
            page_number = pdf_page["page_number"]
            direct_text = pdf_page["text"]
            if pdf_page["ocr_may_be_required"]:
                try:
                    rendered = render_pdf_page(
                        path, page_number - 1,
                        max_dimension=max_image_dimension,
                        max_pixels=max_image_pixels,
                    )
                    prepared = preprocess_image(
                        rendered, grayscale=True, denoise=True,
                        contrast=True, threshold=False, deskew=False,
                    )
                    ocr = recognize_image(
                        prepared, page_number=page_number,
                        tesseract_path=tesseract_path,
                        timeout_seconds=ocr_timeout_seconds,
                    )
                    if inspection_dir:
                        cache_dir = Path(inspection_dir) / (inspection_key or path.stem)
                        cache_dir.mkdir(parents=True, exist_ok=True)
                        try:
                            import cv2
                            cv2.imwrite(str(cache_dir / f"ocr_page_{page_number}.png"), prepared)
                        except Exception:
                            pass
                    page_text = ocr["text"].strip() or direct_text
                    page_results.append({
                        "page_number": page_number,
                        "text": page_text,
                        "character_count": len(page_text),
                        "processing_method": "ocr" if ocr["text"].strip() else "direct_text",
                        "ocr_may_be_required": True,
                        "ocr_confidence": ocr["average_confidence"],
                        "bounding_boxes": ocr["bounding_boxes"],
                        "ocr_image_width": ocr["image_width"],
                        "ocr_image_height": ocr["image_height"],
                        "coordinate_space": ocr["coordinate_space"],
                    })
                except (OcrUnavailableError, ImageProcessingError) as exc:
                    ocr_warning.append(f"Page {page_number}: {exc}")
                    page_results.append({
                        "page_number": page_number,
                        "text": direct_text,
                        "character_count": len(direct_text),
                        "processing_method": "direct_text",
                        "ocr_may_be_required": True,
                        "ocr_confidence": None,
                        "bounding_boxes": [],
                    })
            else:
                page_results.append({
                    "page_number": page_number,
                    "text": direct_text,
                    "character_count": len(direct_text),
                    "processing_method": "direct_text",
                    "ocr_may_be_required": False,
                    "ocr_confidence": None,
                    "bounding_boxes": [],
                })
        raw_combined_text = "\n\n".join(page["text"] for page in page_results)

    elif suffix in SUPPORTED_IMAGE_EXTENSIONS:
        image = load_image(path, max_dimension=max_image_dimension, max_pixels=max_image_pixels)
        prepared = preprocess_image(
            image, grayscale=True, denoise=True,
            contrast=True, threshold=False, deskew=False,
        )
        try:
            ocr = recognize_image(
                prepared, page_number=1, tesseract_path=tesseract_path,
                timeout_seconds=ocr_timeout_seconds,
            )
            if inspection_dir:
                cache_dir = Path(inspection_dir) / (inspection_key or path.stem)
                cache_dir.mkdir(parents=True, exist_ok=True)
                try:
                    import cv2
                    cv2.imwrite(str(cache_dir / "ocr_page_1.png"), prepared)
                except Exception:
                    pass
            combined_text = ocr["text"].strip()
            ocr_confidence = ocr["average_confidence"]
            bounding_boxes = ocr["bounding_boxes"]
            ocr_image_width = ocr["image_width"]
            ocr_image_height = ocr["image_height"]
            coordinate_space = ocr["coordinate_space"]
        except OcrUnavailableError as exc:
            combined_text = ""
            ocr_confidence = None
            bounding_boxes = []
            ocr_image_width = None
            ocr_image_height = None
            coordinate_space = None
            ocr_warning = [f"Page 1: {exc}"]
        page_results = [{
            "page_number": 1,
            "text": combined_text,
            "character_count": len(combined_text),
            "processing_method": "ocr",
            "ocr_may_be_required": True,
            "ocr_confidence": ocr_confidence,
            "bounding_boxes": bounding_boxes,
            "ocr_image_width": ocr_image_width,
            "ocr_image_height": ocr_image_height,
            "coordinate_space": coordinate_space,
        }]
        pdf_result = {"page_count": 1}
        raw_combined_text = combined_text
    else:
        raise PdfProcessingError("Unsupported document format. Use PDF, JPG, JPEG or PNG.")

    has_ocr = any(page["processing_method"] == "ocr" for page in page_results)
    if has_ocr:
        normalized = normalize_structured_ocr_text(raw_combined_text)
        normalized_text = normalized["normalized_text"]
        normalization_warnings = normalized["normalization_warnings"]
        raw_ocr_text = raw_combined_text
    else:
        normalized_text = raw_combined_text
        normalization_warnings = []
        raw_ocr_text = None

    classification = classify_document(normalized_text)
    extracted = extract_document(classification["document_type"], normalized_text)
    if classification["document_type"] == "Invoice":
        if suffix == ".pdf":
            line_items = extract_pdf_line_items(str(path))
            if not line_items.get("items"):
                line_items = extract_line_items(normalized_text, None, 1)
        else:
            ocr_boxes = page_results[0].get("bounding_boxes", []) if page_results else []
            line_items = extract_ocr_line_items(ocr_boxes, 1)
            if not line_items.get("items"):
                line_items = extract_line_items(normalized_text, ocr_boxes, 1)
    else:
        line_items = {"items": [], "explanation": "Line-item extraction applies to invoices."}
    validation = validate_document(classification["document_type"], extracted)
    if classification["document_type"] == "Invoice":
        line_warnings = validate_line_items(line_items, extracted)
        validation["warnings"].extend(line_warnings)
        if line_warnings and validation["status"] == "processed":
            validation["status"] = "needs_review"
    if normalization_warnings:
        validation["warnings"].extend(normalization_warnings)
        if validation["status"] == "processed":
            validation["status"] = "needs_review"
    if "ocr_warning" in locals() and ocr_warning:
        validation["warnings"].extend(ocr_warning)
        if validation["status"] == "processed":
            validation["status"] = "needs_review"

    duration = time.perf_counter() - started
    result = {
        "metadata": {
            "filename": path.name,
            "page_count": pdf_result["page_count"],
            "overall_duration_seconds": duration,
            "processing_status": validation["status"],
        },
        "combined_text": raw_combined_text,
        "raw_ocr_text": raw_ocr_text,
        "normalized_text": normalized_text,
        "normalization_warnings": normalization_warnings,
        "pages": page_results,
        "classification": classification,
        "extracted_fields": extracted,
        "line_items": line_items,
        "validation": validation,
    }
    return _json_safe(result)
