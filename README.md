# Unfold — Intelligent Document Processing Platform

Unfold is a local document-processing portfolio project for PDFs and images. It combines embedded-text extraction, Tesseract OCR, rule-based classification and extraction, validation, human review, exports and analytics in a modular Python and React application.

The project is an engineering MVP, not a production document-AI service.

## Problem statement

Organizations commonly receive documents in inconsistent digital and scanned formats. Unfold explores a practical workflow for converting those documents into reviewable structured fields while keeping uncertain OCR and extraction results visible to a human reviewer.

## Key capabilities

- PDF, JPG, JPEG and PNG upload.
- PyMuPDF embedded-text extraction and OCR routing.
- CPU-based Tesseract OCR with word coordinates and confidence.
- Conservative OCR normalization for structured identifiers and dates.
- Rule-based invoice, receipt and general-document classification.
- Structured field extraction and validation.
- Original extraction and corrected reviewer values kept separately.
- Human review, approval and reprocessing workflows.
- JSON, CSV and Excel exports.
- SQLite document persistence.
- Dashboard, history, analytics and synthetic evaluation views.

## System architecture

```mermaid
flowchart LR
    U[User / Browser] --> F[React Frontend]
    F -->|REST / multipart| A[FastAPI]
    A --> P[Document Pipeline]
    P --> PDF[PyMuPDF]
    P --> IMG[OpenCV / Pillow]
    P --> OCR[Tesseract]
    P --> C[Classifier]
    C --> E[Extractor]
    E --> V[Validator]
    A --> DB[(SQLite)]
    A --> UP[Managed uploads]
    A --> EX[Export responses]
```

## Document pipeline

```mermaid
flowchart TD
    I[Input document] --> X[Format and size validation]
    X --> T{PDF or image}
    T -->|PDF| R[Page processing]
    R --> D[Embedded text]
    R --> O[OCR routing]
    T -->|Image| IM[Image preprocessing]
    O --> IM
    D --> N[OCR-aware normalization]
    IM --> OCR[Tesseract OCR]
    OCR --> N
    N --> CL[Classification]
    CL --> EX[Field extraction]
    EX --> VA[Validation]
    VA --> HR[Human review]
    HR --> EXP[JSON / CSV / XLSX]
```

For PDF pages, embedded text is preferred; low-text pages may be routed to OCR. OCR and direct-text processing are tracked separately. Raw OCR text is retained and separate normalized text is used for conservative structured extraction.

## Technology stack

- Python 3.10
- FastAPI and Uvicorn
- SQLite (`sqlite3`)
- PyMuPDF
- OpenCV, Pillow and NumPy
- Tesseract OCR and pytesseract
- Pydantic
- React and Vite
- Tailwind CSS
- React Router
- Recharts
- Lucide React
- OpenPyXL

## Project structure

```text
Unfold/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── evaluate.py
│   └── requirements.txt
├── frontend/
│   └── src/
├── data/
│   ├── uploads/
│   └── exports/
├── evaluation/
│   ├── dataset/
│   ├── ground_truth/
│   └── evaluation_report.json
├── docs/
└── samples/
```

## Installation

Windows 11 is the primary target environment. A Python 3.10 virtual environment and Node.js/npm are required.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
cd frontend
npm install
```

### Tesseract OCR on Windows

Install Tesseract OCR separately and ensure English language data is available. The backend checks `tesseract` on `PATH` and the usual `C:\Program Files\Tesseract-OCR\tesseract.exe` location.

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

## Start the application

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

Local URLs:

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`

The frontend API base is configured by `VITE_API_BASE_URL`.

## Application pages

- Overview: database-backed operational summary.
- Upload: multipart document upload and processing.
- History: search, filters, pagination, preview/download, reprocessing and deletion.
- Workspace: document preview, extracted fields, corrections, validation and export.
- Analytics: operational processing and review analytics.
- Evaluation: actual synthetic benchmark report.

## Advanced document inspection

OCR-processed pages expose private exact OCR-input images, input dimensions and Tesseract bounding boxes through document-scoped API routes. Preprocessing previews can be generated on demand for original, grayscale, denoise, contrast, threshold and actual OCR-input representations.

Invoice line items use conservative header and spatial-row heuristics. Extraction is not guaranteed for complex tables, merged cells or incomplete scans; automatic items remain separate from human corrections.

## API and human review

The actual routes are documented in [docs/api-contract.md](docs/api-contract.md). Important review behavior:

- AI output is stored separately from corrections.
- Corrections are merged, schema-validated and revalidated.
- Blocking validation errors prevent approval.
- Editing an approved document resets its review status to `not_reviewed`.
- Exports prefer latest valid corrected fields.

## Evaluation

The 12-document synthetic benchmark is reproducible and independent of operational uploads.

Generate and run:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_dataset.py
.\.venv\Scripts\python.exe backend\evaluate.py
```

Latest saved report:

- Dataset: 12 documents (7 invoices, 3 receipts, 2 general documents).
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Field extraction accuracy: 82.86% under the report’s field denominator.
- OCR CER: 0.100514.
- OCR WER: 0.091667.
- Direct-text CER: 0.007804.
- Direct-text WER: 0.0.
- Mean OCR confidence: 95.38% (OCR confidence is not accuracy).
- Successful/failed documents: 12/0.
- Processing methods recorded: 8 direct-text pages and 5 OCR pages.

The processing-method breakdown is page-based; dataset size is document-based. The preprocessing subset showed identical CER/WER across tested original, grayscale, existing preprocessing and adaptive-threshold methods. These synthetic results are not production-grade guarantees.

See [docs/evaluation.md](docs/evaluation.md).

## Extended 50-document benchmark

The separate extended benchmark contains 15 digital PDF invoices, 15 scanned invoices, 10 receipts, 5 general documents and 5 multipage/mixed documents. Generate and run it independently:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_extended_dataset.py
.\.venv\Scripts\python.exe backend/evaluate_extended.py
```

The report is saved to `evaluation/evaluation_extended_report.json` and is available from `/api/v1/evaluation/extended`. The original 12-document report is preserved unchanged.

Latest audited extended run:

- 50 documents, 50 successes, 0 failures.
- Classification accuracy and macro F1: 1.0.
- Audited field extraction accuracy: 90.99% using the report's correct/incorrect/missing/unexpected denominator.
- Mean OCR confidence: 95.40%.
- Mean/median/P95 processing duration from saved report: 2.1455 s / 0.0583 s / 5.6595 s.
- Digital-PDF/mixed-multipage OCR CER: 0.0262 / 0.0503 after audited ground truth.
- Rotated scan OCR WER: 0.0537.
- Audited financial-validation precision/recall/F1: 1.0 / 1.0 / 1.0.
- Audited line-item report: 65 expected rows, 55 predicted rows, 35 matched/exact, 30 missing and 20 unexpected.

These are controlled synthetic results, not real-world production guarantees.

## Testing

Backend syntax:

```powershell
python -m compileall -q backend
```

Backend tests:

```powershell
python -m unittest discover -s backend/tests -t . -v
```

Frontend:

```powershell
cd frontend
npm run build
```

## Known limitations

- Rule-based classification and extraction are layout-sensitive.
- OCR quality depends on source quality and Tesseract language data.
- Mixed-language and handwritten OCR are not specially supported.
- Synthetic evaluation is small and is not real-world validation.
- No authentication, cloud storage or production deployment is included.
- The backend is intended for local, single-user use.

## Future enhancements

- Broader labelled evaluation datasets.
- Layout-aware extraction improvements.
- Review schema improvements.
- Additional export and operational integrations.
- Background-job infrastructure, authentication and deployment only when explicitly required.

## Author

Sapna Rathore  
Artificial Intelligence and Data Science Student

- GitHub: https://github.com/sapnarathore0810
- LinkedIn: https://www.linkedin.com/in/sapna-rathore

Dependency license review remains to be completed before redistribution or a commercial deployment.
