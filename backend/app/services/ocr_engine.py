"""Tesseract OCR integration and structured OCR output."""

from pathlib import Path
import shutil
import time
from typing import Any

import cv2
import numpy as np
import pytesseract


DEFAULT_TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class OcrUnavailableError(Exception):
    """Raised when Tesseract cannot be used."""


def discover_tesseract(configured_path: str | None = None) -> str:
    if configured_path:
        if Path(configured_path).is_file():
            return configured_path
        raise OcrUnavailableError(f"Tesseract executable was not found: {configured_path}")
    configured = shutil.which("tesseract")
    if configured:
        return configured
    if Path(DEFAULT_TESSERACT_PATH).is_file():
        return DEFAULT_TESSERACT_PATH
    raise OcrUnavailableError("Tesseract OCR executable is unavailable.")


def is_ocr_available(configured_path: str | None = None) -> bool:
    try:
        discover_tesseract(configured_path)
        return True
    except OcrUnavailableError:
        return False


def english_language_available(tesseract_path: str) -> bool:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    try:
        languages = pytesseract.get_languages(config="")
        return "eng" in languages
    except Exception:
        return False


def recognize_image(
    image: np.ndarray,
    page_number: int = 1,
    tesseract_path: str | None = None,
    language: str = "eng",
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    if image is None or image.size == 0:
        raise OcrUnavailableError("OCR requires a non-empty image.")
    executable = discover_tesseract(tesseract_path)
    pytesseract.pytesseract.tesseract_cmd = executable
    if language == "eng" and not english_language_available(executable):
        raise OcrUnavailableError("The English (eng) OCR language data is unavailable.")

    started = time.perf_counter()
    try:
        text = pytesseract.image_to_string(
            image, lang=language, timeout=timeout_seconds
        )
        data = pytesseract.image_to_data(
            image, lang=language, config="",
            output_type=pytesseract.Output.DICT, timeout=timeout_seconds,
        )
    except (pytesseract.TesseractNotFoundError, RuntimeError, TimeoutError) as exc:
        raise OcrUnavailableError(f"OCR processing failed: {exc}") from exc
    except Exception as exc:
        raise OcrUnavailableError(f"OCR processing failed: {exc}") from exc

    boxes: list[dict[str, Any]] = []
    confidences: list[float] = []
    for index, raw_text in enumerate(data.get("text", [])):
        word = str(raw_text).strip()
        if not word:
            continue
        try:
            confidence = float(data["conf"][index])
        except (TypeError, ValueError, IndexError):
            continue
        if confidence < 0 or confidence > 100:
            continue
        confidences.append(confidence)
        boxes.append({
            "text": word,
            "left": int(data["left"][index]),
            "top": int(data["top"][index]),
            "width": int(data["width"][index]),
            "height": int(data["height"][index]),
            "confidence": confidence,
            "page_number": page_number,
        })

    duration = time.perf_counter() - started
    average_confidence = sum(confidences) / len(confidences) if confidences else None
    return {
        "text": text,
        "bounding_boxes": boxes,
        "average_confidence": average_confidence,
        "duration_seconds": duration,
        "page_number": page_number,
        "image_width": int(image.shape[1]),
        "image_height": int(image.shape[0]),
        "coordinate_space": "ocr_input_pixels",
    }
