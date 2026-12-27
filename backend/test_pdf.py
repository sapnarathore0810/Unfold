"""Command-line smoke test for the PDF page extraction module."""

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.pdf_processor import PdfProcessingError, process_pdf


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract embedded text from a PDF and route OCR candidates."
    )
    parser.add_argument("pdf_path", help="Path to the PDF file")
    args = parser.parse_args()

    try:
        result = process_pdf(args.pdf_path)
    except (PdfProcessingError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
