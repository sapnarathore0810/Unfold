"""Page-level PDF text extraction and OCR-routing support."""

from pathlib import Path
from typing import Any

import pymupdf


DEFAULT_MINIMUM_MEANINGFUL_CHARS = 50


class PdfProcessingError(Exception):
    """Raised when a PDF cannot be safely processed."""


def _count_meaningful_characters(text: str) -> int:
    """Count alphanumeric characters as meaningful extracted text."""
    return sum(1 for character in text if character.isalnum())


def process_pdf(
    file_path: str | Path,
    minimum_meaningful_chars: int = DEFAULT_MINIMUM_MEANINGFUL_CHARS,
) -> dict[str, Any]:
    """Extract embedded text page by page and flag possible OCR candidates.

    The OCR-routing heuristic is simple and configurable: a page may need OCR
    when its meaningful alphanumeric character count is below
    ``minimum_meaningful_chars``. This is not an OCR decision and can misroute
    mixed-content pages (for example, pages with a small amount of embedded
    text plus scanned images) or valid short-text pages.

    Args:
        file_path: Path to the PDF to inspect.
        minimum_meaningful_chars: Minimum meaningful characters expected on a
            page before it is considered not OCR-required.

    Raises:
        PdfProcessingError: If the path or PDF is invalid or cannot be read.
    """
    if minimum_meaningful_chars < 0:
        raise PdfProcessingError("minimum_meaningful_chars cannot be negative.")

    pdf_path = Path(file_path).expanduser()
    if not pdf_path.exists():
        raise PdfProcessingError(f"PDF file does not exist: {pdf_path}")
    if not pdf_path.is_file():
        raise PdfProcessingError(f"PDF path is not a file: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise PdfProcessingError("The supplied file does not have a .pdf extension.")

    try:
        with pdf_path.open("rb") as source:
            header = source.read(1024)
    except OSError as exc:
        raise PdfProcessingError(f"Could not read PDF file: {exc}") from exc

    if b"%PDF-" not in header:
        raise PdfProcessingError("The supplied file is not a valid PDF document.")

    try:
        with pymupdf.open(str(pdf_path)) as document:
            if not document.is_pdf:
                raise PdfProcessingError("The supplied file is not a PDF document.")
            if document.needs_pass or document.is_encrypted:
                raise PdfProcessingError(
                    "The PDF is password-protected or otherwise encrypted."
                )

            page_results: list[dict[str, Any]] = []
            combined_text_parts: list[str] = []
            ocr_required_page_count = 0

            for page_index in range(document.page_count):
                page = document.load_page(page_index)
                page_text = page.get_text("text")
                character_count = len(page_text)
                meaningful_character_count = _count_meaningful_characters(page_text)
                ocr_may_be_required = (
                    meaningful_character_count < minimum_meaningful_chars
                )

                if ocr_may_be_required:
                    ocr_required_page_count += 1

                combined_text_parts.append(page_text)
                page_results.append(
                    {
                        "page_number": page_index + 1,
                        "text": page_text,
                        "character_count": character_count,
                        "ocr_may_be_required": ocr_may_be_required,
                    }
                )

            return {
                "file_name": pdf_path.name,
                "page_count": len(page_results),
                "combined_text": "\n\n".join(combined_text_parts),
                "pages": page_results,
                "ocr_required_page_count": ocr_required_page_count,
            }
    except PdfProcessingError:
        raise
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, RuntimeError) as exc:
        raise PdfProcessingError(f"The PDF is invalid or corrupted: {exc}") from exc
    except Exception as exc:
        raise PdfProcessingError(f"Could not process PDF: {exc}") from exc
