# Unfold — Intelligent Document Processing Platform

**Beyond paperwork.**

Unfold is a local, full-stack document intelligence application for processing PDFs and images, extracting structured information, validating results and supporting human review. It combines embedded-text PDF processing, Tesseract OCR, computer vision preprocessing, rule-based classification and extraction, SQLite persistence and a React review workspace.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=263238)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tesseract OCR](https://img.shields.io/badge/Tesseract_OCR-5.5.6-5B8C5A)

## Overview

Organizations frequently receive documents as PDFs, scans and photographs. Manual review is repetitive, error-prone and difficult to scale, especially when documents contain mixed layouts, tables and inconsistent financial fields.

Unfold provides a local workflow that:

- accepts PDFs, JPG/JPEG and PNG documents;
- extracts embedded text or routes low-text pages to OCR;
- classifies invoices, receipts and general documents;
- extracts fields and invoice line items;
- validates financial relationships;
- preserves original and reviewed values separately;
- supports exports and operational analytics.

The project is an engineering MVP and portfolio platform, not a production-certified document-processing system.

## Key features

- PDF and scanned image ingestion.
- PyMuPDF embedded-text extraction and page-level OCR routing.
- Tesseract OCR with word-level boxes and confidence.
- OpenCV/Pillow image preprocessing.
- Explainable rule-based invoice, receipt and general-document classification.
- Structured invoice and receipt field extraction.
- Conservative OCR identifier/date normalization.
- Layout-aware invoice line-item extraction from PDF word coordinates and OCR boxes.
- Invoice-level and line-item validation.
- Human review, correction, revalidation and approval.
- Original, latest, corrected and effective extraction kept distinct.
- OCR Inspector and preprocessing preview APIs/UI.
- Document search, filters, pagination and history.
- JSON, CSV and Excel exports.
- Operational dashboard and analytics.
- Synthetic 12-document and 50-document evaluation reports.

## Screenshots

### Homepage

![Homepage](docs/screenshots/HOMEPAGE.png)

### Overview Dashboard

![Overview Dashboard](docs/screenshots/DASHBOARD.png)

### OCR Inspector and Document Intelligence Workspace

![OCR Inspector and Document Intelligence Workspace](docs/screenshots/OCR.png)

### Analytics Dashboard

![Analytics Dashboard](docs/screenshots/ANALYTICS.png)

## System architecture

```mermaid
flowchart LR
    U[User] --> L[Public React landing page]
    U --> F[React and Vite workspace]
    F -->|Fetch / multipart| API[FastAPI API]
    API --> PIPE[Document pipeline]
    PIPE --> PDF[PyMuPDF]
    PIPE --> CV[OpenCV and Pillow]
    CV --> OCR[Tesseract OCR]
    PDF --> OCR
    PIPE --> CLASS[Rule-based classification]
    CLASS --> EXTRACT[Field and line-item extraction]
    EXTRACT --> VALID[Financial and data validation]
    VALID --> REVIEW[Human review]
    REVIEW --> EXPORT[JSON CSV XLSX]
    API --> DB[(SQLite)]
    API --> UPLOADS[(Private runtime uploads)]
    API --> INSPECT[(Private OCR and preview files)]
    API --> EVAL[Saved evaluation reports]
```

## Document intelligence pipeline

```mermaid
flowchart TD
    A[Upload PDF or image] --> B[Validate format signature and size]
    B --> C{Document type}
    C -->|PDF| D[Process pages in order]
    D --> E[Extract embedded text]
    E --> F{Meaningful text heuristic}
    F -->|Sufficient| G[Use direct text]
    F -->|Low text| H[Render page and run OCR]
    C -->|Image| I[Load bounded image]
    I --> J[Preprocess selected image]
    J --> H
    G --> K[Normalize structured text]
    H --> K
    K --> L[Classify document]
    L --> M[Extract fields]
    L --> N[Extract line items]
    M --> O[Validate fields and arithmetic]
    N --> O
    O --> P[Persist original and processing results]
    P --> Q[Human review corrections]
    Q --> R[Revalidation approval and export]
```

Digital PDF pages with usable embedded text normally use direct-text extraction. Low-text pages may be routed to rendering and OCR. OCR routing is a heuristic and can misclassify mixed-content pages.

## Technology stack

| Area | Technologies |
|---|---|
| Frontend | React 19, Vite, JavaScript, Tailwind CSS, React Router, Recharts, Lucide React |
| Backend | Python 3.10, FastAPI, Uvicorn, Pydantic |
| Computer vision | OpenCV, Pillow, NumPy |
| OCR | Tesseract OCR 5.5.6, pytesseract |
| Documents | PyMuPDF |
| Database | Python `sqlite3`, SQLite |
| Exports | Python JSON/CSV modules, OpenPyXL |
| Evaluation | Python standard library, synthetic fixtures, JSON reports |
| Testing | unittest, FastAPI TestClient |

## Engineering concepts demonstrated

- Optical character recognition and OCR confidence handling.
- Computer vision preprocessing and bounded image operations.
- Rule-based NLP for classification and contextual field extraction.
- Spatial document understanding using PDF/OCR coordinates.
- Document coordinate transformations and OCR overlays.
- Human-in-the-loop review and approval.
- Decimal-based financial validation.
- REST API design and multipart uploads.
- Local SQLite persistence and backward-compatible JSON extensions.
- Synthetic benchmark generation, CER/WER, classification and field metrics.

No custom deep-learning model or trained transformer is claimed.

## Project structure

```text
Unfold/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── schemas/
│   │   └── services/
│   ├── evaluate.py
│   ├── evaluate_extended.py
│   ├── requirements.txt
│   └── tests/
├── docs/
│   ├── api-contract.md
│   ├── architecture.md
│   ├── concepts.md
│   ├── evaluation.md
│   ├── troubleshooting.md
│   └── screenshots/
├── evaluation/
│   ├── dataset/
│   ├── extended_dataset/
│   ├── ground_truth/
│   ├── extended_ground_truth/
│   ├── evaluation_report.json
│   └── evaluation_extended_report.json
├── frontend/
│   ├── src/
│   ├── package.json
│   └── package-lock.json
├── samples/
└── data/
    ├── uploads/
    └── exports/
```

Runtime environments, dependencies, build output, private uploads and caches are not listed.

## Evaluation and benchmarking

### Historical 12-document benchmark

From [evaluation/evaluation_report.json](evaluation/evaluation_report.json):

- Dataset: 12 documents.
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Field extraction accuracy: 82.86%.
- OCR CER: 0.100514.
- OCR WER: 0.091667.
- Direct-text CER: 0.007804.
- Direct-text WER: 0.0.
- Mean OCR confidence: 95.38%.
- Success/failure: 12/0.

Processing-method breakdown in that report:

- 8 direct-text pages.
- 5 OCR pages.

### Audited 50-document benchmark

From [evaluation/evaluation_extended_report.json](evaluation/evaluation_extended_report.json):

- Dataset: 50 documents.
- Composition: 15 digital PDF invoices, 15 scanned invoices, 10 receipts, 5 general documents and 5 mixed/multipage documents.
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Audited field extraction accuracy: 90.99%.
- Mean OCR confidence: 95.40%.
- 50 successes and 0 failures.
- Processing mean/median/P95 duration in the saved report: 2.1455 s / 0.0583 s / 5.6595 s.
- Mixed/multipage CER/WER: 0.050336 / 0.0 in the latest audited report.
- Line items: 65 expected rows, 55 predicted, 35 matched/exact, 30 missing and 20 unexpected.
- Financial validation: TP/FP/TN/FN 2/0/33/0; precision/recall/F1 1.0.

The benchmark run and report were generated in a synthetic Windows/Python environment. OCR confidence is not OCR or extraction accuracy.

The audit also identified that 100% classification and perfect financial counts may reflect repetitive synthetic templates and narrow labels. Synthetic benchmark results are not real-world production guarantees.

## Installation and setup

### Prerequisites

- Python 3.10.
- Node.js and npm.
- Tesseract OCR with English language data.
- Windows is the primary verified environment.

### Clone

```bash
git clone https://github.com/sapnarathore0810/Unfold.git
cd Unfold
```

### Backend

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

If activation policy blocks activation, call `.venv\Scripts\python.exe` directly instead.

Verify Tesseract:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
```

The application also checks `tesseract` on `PATH`.

Start FastAPI:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Swagger:

```text
http://127.0.0.1:8000/docs
```

### Frontend

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Local frontend:

```text
http://127.0.0.1:5173
```

Copy [frontend/.env.example](frontend/.env.example) to `frontend/.env` if a backend URL override is required.

## API endpoints

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Backend health |
| POST | `/api/v1/documents` | Multipart upload and processing |
| GET | `/api/v1/documents` | Paginated/searchable history |
| GET | `/api/v1/documents/{id}` | Document detail |
| DELETE | `/api/v1/documents/{id}` | Delete document and managed files |
| GET | `/api/v1/documents/{id}/preview` | Document preview |
| GET | `/api/v1/documents/{id}/download` | Original download |
| POST | `/api/v1/documents/{id}/reprocess` | Reprocess document |
| PATCH | `/api/v1/documents/{id}/review` | Save corrections |
| POST | `/api/v1/documents/{id}/approve` | Approve reviewed document |
| GET | `/api/v1/documents/{id}/export` | Single-document export |
| POST | `/api/v1/exports/batch` | Batch export |
| GET | `/api/v1/documents/{id}/ocr/{page}` | OCR metadata |
| GET | `/api/v1/documents/{id}/ocr/{page}/image` | OCR input image |
| GET | `/api/v1/documents/{id}/preprocessing/{page}` | Preprocessing metadata |
| GET | `/api/v1/dashboard/stats` | Operational dashboard |
| GET | `/api/v1/analytics` | Extended operational analytics |
| GET | `/api/v1/evaluation` | Saved original evaluation |
| GET | `/api/v1/evaluation/extended` | Saved 50-document evaluation |

See [docs/api-contract.md](docs/api-contract.md) for payload and response details.

## Usage workflow

1. Upload a PDF or supported image.
2. Wait for processing to complete.
3. Open the document workspace.
4. Inspect original text, fields, OCR evidence or preprocessing.
5. Correct extracted fields or line items.
6. Review validation warnings and errors.
7. Approve when blocking checks pass.
8. Export corrected or original effective values as JSON, CSV or XLSX.

## Testing and reproducibility

Backend syntax:

```powershell
python -m compileall -q backend
```

Backend tests:

```powershell
python -m unittest discover -s backend/tests -t . -v
```

Frontend build:

```powershell
cd frontend
npm run build
```

Generate and run historical 12-document evaluation:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_dataset.py
.\.venv\Scripts\python.exe backend/evaluate.py
```

Generate and run 50-document evaluation:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_extended_dataset.py
.\.venv\Scripts\python.exe backend/evaluate_extended.py
```

## Privacy and data handling

Unfold is designed for local, single-user development. Documents are stored in runtime directories, OCR/inspection derivatives are private managed files and SQLite stores operational metadata/results locally.

- `.venv`, `node_modules`, frontend build output and Python caches are ignored.
- Database files, uploads and exports are ignored from Git.
- CORS is intended to remain restricted to local frontend origins.
- Authentication, encryption-at-rest, audit-grade access control and production deployment are not implemented.

Private documents should not be committed or placed in public screenshots.

## Limitations

- Rule-based layouts are sensitive to document structure.
- OCR quality depends on Tesseract language data and source quality.
- Complex tables, merged cells and unusual layouts may not reconstruct reliably.
- Scanned and mixed/multipage line-item extraction remains limited.
- Synthetic benchmarks do not establish real-world production accuracy.
- Classification templates are repetitive and 100% synthetic accuracy should not be generalized.
- No custom trained ML/deep-learning model is included.
- Frontend and backend are intended for local use, not public deployment.

## Future roadmap

- More diverse layouts and held-out labelled datasets.
- Improved OCR and table reconstruction.
- Additional document formats and multilingual OCR.
- Authentication and access controls.
- Production deployment and hardened storage.
- Broader export and review integrations.

## Author

**Sapna Rathore**  
Artificial Intelligence & Data Science Student  
Terna Engineering College

- GitHub: https://github.com/sapnarathore0810
- LinkedIn: https://www.linkedin.com/in/sapna-rathore

No project license is included unless approved separately.
