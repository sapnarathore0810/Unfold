# Unfold Architecture

## Components

### Frontend

The React/Vite frontend provides overview, upload, history, extraction review, analytics and evaluation pages. It calls the FastAPI API through a centralized fetch client and uses local CORS origins.

### Backend

FastAPI provides versioned `/api/v1` routes. A local SQLite database stores document metadata and JSON processing/review data. Managed uploads are stored under `data/uploads/`.

### Processing pipeline

1. Validate filename, MIME/extension, size and content.
2. Store a uniquely named copy and hash it.
3. Detect PDF or image.
4. Extract PDF text per page or OCR/rasterize pages.
5. Apply conservative OCR normalization separately from raw OCR evidence.
6. Classify the document.
7. Extract structured fields.
8. Validate extraction and financial relationships.
9. Persist processing and validation results.
10. Allow human review and exports.

## OCR routing

Digital PDF pages use embedded text where the heuristic considers text sufficient. Low-text pages may be rendered and OCR processed. For images, preprocessing is used before Tesseract. Raw OCR text is preserved; normalized text is extraction input only.

## Human review

Original AI extraction and corrected extraction are separate database fields. Corrections are schema-validated, merged with effective fields and business-validated again. Blocking errors or configured blocking warnings prevent approval.

## Exports

JSON, CSV and XLSX exports prefer corrected fields when present. Spreadsheet values beginning with formula characters are neutralized.

## Analytics and evaluation

Operational analytics are calculated from SQLite. Synthetic evaluation is separate: a CLI runs the pipeline against independent ground truth and saves a JSON report for API and frontend retrieval.
