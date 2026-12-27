"""Image loading, bounded preprocessing and PDF page rendering utilities."""

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pymupdf


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


class ImageProcessingError(Exception):
    """Raised for unsupported or invalid image input."""


def load_image(file_path: str | Path, max_dimension: int = 8000, max_pixels: int = 24_000_000) -> np.ndarray:
    path = Path(file_path).expanduser()
    if not path.exists() or not path.is_file():
        raise ImageProcessingError(f"Image file does not exist: {path}")
    if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ImageProcessingError("Unsupported image format. Use JPG, JPEG or PNG.")

    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ImageProcessingError("The image is corrupted or could not be decoded.")
    height, width = image.shape[:2]
    if width > max_dimension or height > max_dimension or width * height > max_pixels:
        raise ImageProcessingError("Image dimensions or pixel count exceed processing limits.")
    return image


def preprocess_image(
    image: np.ndarray,
    grayscale: bool = True,
    denoise: bool = True,
    contrast: bool = True,
    threshold: bool = True,
    deskew: bool = False,
) -> np.ndarray:
    if image is None or image.size == 0:
        raise ImageProcessingError("Cannot preprocess an empty image.")
    if image.dtype != np.uint8:
        image = cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    if grayscale and len(image.shape) == 3:
        processed = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        processed = image.copy()

    if deskew:
        deskew_source = processed
        if len(deskew_source.shape) == 3:
            deskew_source = cv2.cvtColor(deskew_source, cv2.COLOR_BGR2GRAY)
        processed = _deskew(deskew_source)
    if denoise:
        processed = cv2.fastNlMeansDenoising(processed, h=10)
    if contrast:
        if len(processed.shape) == 3:
            processed = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
        processed = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(processed)
    if threshold:
        if len(processed.shape) == 3:
            processed = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
        processed = cv2.adaptiveThreshold(
            processed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 11,
        )
    return processed


def _deskew(image: np.ndarray) -> np.ndarray:
    coords = np.column_stack(np.where(image < 220))
    if coords.size == 0:
        return image
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    elif angle > 45:
        angle = 90 - angle
    if abs(angle) < 0.1 or abs(angle) > 15:
        return image
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width // 2, height // 2), angle, 1.0)
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def render_pdf_page(
    pdf_path: str | Path, page_index: int, dpi: int = 150,
    max_dimension: int = 8000, max_pixels: int = 24_000_000,
) -> np.ndarray:
    if dpi < 72 or dpi > 300:
        raise ImageProcessingError("PDF render DPI must be between 72 and 300.")
    try:
        with pymupdf.open(str(pdf_path)) as document:
            if page_index < 0 or page_index >= document.page_count:
                raise ImageProcessingError("PDF page index is out of range.")
            page = document.load_page(page_index)
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72), alpha=False)
            height, width = pixmap.height, pixmap.width
            if width > max_dimension or height > max_dimension or width * height > max_pixels:
                pixmap = None
                raise ImageProcessingError("Rendered page dimensions or pixel count exceed processing limits.")
            image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(height, width, pixmap.n)
            if pixmap.n == 4:
                image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
            else:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            return image.copy()
    except ImageProcessingError:
        raise
    except Exception as exc:
        raise ImageProcessingError(f"Could not render PDF page: {exc}") from exc
