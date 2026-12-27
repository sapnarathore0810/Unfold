# Unfold — AI-Powered Intelligent Document Processing & Information Extraction Platform

**Beyond paperwork.**

Unfold is an applied AI engineering and data science project for processing PDFs, scanned documents and images. It combines computer vision, OCR, rule-based NLP, spatial document understanding, structured information extraction, validation, human review and quantitative synthetic benchmarking.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=263238)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tesseract OCR](https://img.shields.io/badge/Tesseract_OCR-5.5.6-5B8C5A)

## Real-world problem

Organizations receive documents across inconsistent formats: searchable PDFs, scans, photographs, tables and documents with missing or ambiguous fields. Manual extraction is repetitive, difficult to audit and prone to transcription and validation errors.

Unfold addresses this problem by turning document intake into a traceable workflow: detect the document format, extract text, classify the document, identify structured fields and tables, validate financial relationships, route uncertainty to human review and export usable data.

The system is intentionally explainable: extraction evidence and OCR word coordinates remain available rather than presenting a single opaque result.

## AI/DS solution overview

Unfold is an intelligent document processing (IDP) system built from established computer vision, OCR and rule-based information-extraction components. It demonstrates:

- adaptive routing between embedded PDF text and OCR;
- OCR confidence and word-boundary evidence;
- document classification;
- contextual and regular-expression-based field extraction;
- spatial invoice table reconstruction;
- uncertainty-aware validation;
- human-in-the-loop correction and approval;
- reproducible synthetic benchmarks and failure analysis.

Unfold does not claim custom-trained machine-learning or deep-learning models, LLM integration or production-grade accuracy.

## Core AI engineering capabilities

- **Intelligent OCR:** Tesseract OCR for scanned pages and images.
- **Adaptive OCR routing:** direct embedded-text extraction for usable PDF pages; OCR for low-text pages.
- **Computer vision preprocessing:** grayscale, denoise, contrast enhancement and optional threshold-oriented inspection.
- **Document classification:** explainable rule-based Invoice, Receipt and General document signals.
- **Information extraction:** regex, labels, contextual matching and date/number normalization.
- **Spatial understanding:** PDF and Tesseract word coordinates for table reconstruction.
- **OCR normalization:** conservative repair of suspicious identifier/date whitespace.
- **Uncertainty handling:** missing, ambiguous and inconsistent values remain visible.
- **Human-in-the-loop review:** preserve AI results and reviewer corrections separately.
- **Evaluation:** CER, WER, classification metrics, field outcomes and synthetic benchmarks.

## Document intelligence architecture

```mermaid
flowchart LR
    UI[React landing page and workspace] --> API[FastAPI REST API]
    API --> PIPE[Document processing pipeline]
    PIPE --> PDF[PyMuPDF]
    PIPE --> CV[OpenCV and Pillow]
    CV --> OCR[Tesseract OCR]
    PDF --> OCR
    PIPE --> CLASS[Document classifier]
    CLASS --> EXT[Field and line-item extraction]
    EXT --> VAL[Validation]
    VAL --> REVIEW[Human review]
    REVIEW --> EXP[JSON CSV XLSX exports]
    API --> DB[(SQLite)]
    API --> STORE[(Private runtime files)]
    API --> REPORTS[(Saved evaluation reports)]
```

The frontend and public landing page are separate from the application shell. The backend remains local and single-user; the SQLite operational data and private uploads are not public assets.

## Computer vision and OCR pipeline

```mermaid
flowchart TD
    I[Input PDF or image] --> V[Document and size validation]
    V --> R{PDF or image}
    R -->|PDF| P[Page-level processing]
    P --> D[Embedded text extraction]
    D --> T{Meaningful text?}
    T -->|Yes| DT[Direct text]
    T -->|Low text| RD[Render page]
    R -->|Image| IMG[Bounded image loading]
    IMG --> PP[Grayscale denoise contrast optional threshold]
    RD --> PP
    PP --> OCR[Tesseract OCR]
    DT --> N[Text normalization]
    OCR --> N
```

OCR routing is an implementation heuristic, not a calibrated document-type or OCR-quality model. OCR confidence is reported separately from measured accuracy and from extraction correctness.

## NLP and information extraction

Current extraction is rule-based:

- document keywords and patterns for classification;
- regular expressions for invoice/receipt identifiers and labels;
- contextual field matching;
- date parsing and normalized ISO representations;
- Decimal or precise numeric representations for monetary fields;
- conservative OCR normalization for clearly identifiable dates and identifiers.

Extraction results retain source context where practical. Missing values are not invented to satisfy a schema.

## Layout-aware document understanding

The spatial implementation uses:

- PyMuPDF `get_text("words")` coordinates for digital PDFs;
- Tesseract word boxes for OCR pages;
- header detection and column-boundary inference;
- vertical row alignment;
- horizontal assignment to reconstructed columns;
- multi-word description grouping;
- continuation and repeated-header handling where reliable.

OCR and PDF coordinate spaces are kept separate. OCR Inspector uses the exact OCR-input image and dimension metadata rather than drawing inferred boxes over the original document.

## Validation and uncertainty handling

The validator:

- reports missing required fields;
- validates dates and numeric values;
- flags negative/inconsistent amounts;
- checks invoice subtotal/tax/total relationships when sufficient fields exist;
- applies line-item arithmetic checks only where table completeness is sufficiently reliable;
- returns warnings and blocking errors for human review.

Uncertainty is not silently corrected. Calculated values are not substituted for missing OCR quantities.

## Human-in-the-loop intelligence

The system separates:

- original AI extraction;
- latest automatic extraction;
- corrected human extraction;
- effective export values.

Corrections are schema-validated and revalidated. An approved document is reset to review status when edited. Reprocessing is designed not to overwrite reviewer corrections silently.

## AI evaluation and experimental benchmarking

Unfold includes a 12-document historical benchmark and a separate 50-document extended synthetic benchmark.

Evaluation areas include:

- classification accuracy and confusion matrix;
- precision, recall and F1;
- field extraction outcomes;
- Character Error Rate (CER);
- Word Error Rate (WER);
- OCR confidence;
- processing duration;
- line-item row counts/matching;
- financial validation outcomes;
- preprocessing comparisons;
- failure/error analysis.

### Historical 12-document report

From [evaluation/evaluation_report.json](evaluation/evaluation_report.json):

- Dataset: 12 documents.
- 7 invoices, 3 receipts and 2 general documents.
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Field extraction accuracy: 82.86%.
- OCR CER: 0.100514.
- OCR WER: 0.091667.
- Direct-text CER: 0.007804.
- Direct-text WER: 0.0.
- Mean OCR confidence: 95.38%.
- Success/failure: 12/0.

### Audited 50-document report

From [evaluation/evaluation_extended_report.json](evaluation/evaluation_extended_report.json):

- Dataset: 50 documents.
- 15 digital PDF invoices, 15 scanned invoices, 10 receipts, 5 general documents and 5 mixed/multipage documents.
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Audited field extraction accuracy: 90.99%.
- Mean OCR confidence: 95.40%.
- Success/failure: 50/0.
- Mean/median/P95 processing duration in the saved report: 2.1455 s / 0.0583 s / 5.6595 s.
- Reported line items: 65 expected, 55 predicted, 35 matched/exact, 30 missing and 20 unexpected.
- Saved financial validation: TP/FP/TN/FN 2/0/33/0 and precision/recall/F1 1.0.

OCR confidence is not accuracy. Synthetic benchmark results are not real-world production guarantees. Methodology corrections should be distinguished from extraction algorithm improvements.

## Key engineering challenges and solutions

- **Digital versus scanned documents:** PDF pages use embedded text when sufficient; low-text PDF pages and images can be routed to OCR.
- **OCR recognition errors:** conservative OCR normalization repairs strong date/identifier candidates and preserves uncertain evidence.
- **Invoice table reconstruction:** PDF and OCR spatial coordinates support header/column/row reconstruction.
- **OCR box alignment:** OCR metadata and exact OCR-input dimensions support a shared coordinate system.
- **Human correction persistence:** original/latest/corrected/effective values are stored separately.
- **Benchmark methodology:** prior reports are preserved as historical baselines while audited datasets/reports are kept separate.
- **Laptop efficiency:** bounded images, sequential evaluation and threadpool/background worker choices reduce 8 GB RAM pressure.

## Application screenshots

### Homepage

![Homepage](docs/screenshots/HOMEPAGE.png)

### Overview Dashboard

![Overview Dashboard](docs/screenshots/DASHBOARD.png)

### OCR Inspector and Document Intelligence Workspace

![OCR Inspector and Document Intelligence Workspace](docs/screenshots/OCR.png)

### Analytics Dashboard

![Analytics Dashboard](docs/screenshots/ANALYTICS.png)

## Technology stack

### Computer vision

- OpenCV
- Pillow
- NumPy

### Document intelligence and OCR

- PyMuPDF
- Tesseract OCR
- pytesseract

### NLP and information extraction

- Explainable rule-based classification
- Regular expressions
- Contextual field matching
- Date and numeric normalization
- Spatial table reconstruction algorithms

### Evaluation

- Synthetic ground truth
- Accuracy, precision, recall and F1
- Character Error Rate and Word Error Rate
- Processing-duration measurement

### Backend

- Python 3.10
- FastAPI
- Pydantic
- SQLite

### Frontend

- React
- Vite
- Tailwind CSS
- Recharts
- Lucide React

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
├── data/
│   ├── uploads/
│   └── exports/
├── samples/
└── README.md
```

Virtual environments, dependencies, build output, private uploads and cache files are excluded.

## Installation and usage

### Prerequisites

- Python 3.10
- Node.js/npm
- Tesseract OCR and English language data
- Windows is the primary verified environment

### Clone and backend setup

```bash
git clone https://github.com/sapnarathore0810/Unfold.git
cd Unfold
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Verify Tesseract:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
```

Start FastAPI:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Swagger:

```text
http://127.0.0.1:8000/docs
```

### Frontend setup

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Local frontend:

```text
http://127.0.0.1:5173
```

## API overview

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Backend health |
| POST | `/api/v1/documents` | Upload/process document |
| GET | `/api/v1/documents` | Search/filter/paginate history |
| GET | `/api/v1/documents/{id}` | Document detail |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/documents/{id}/reprocess` | Reprocess document |
| PATCH | `/api/v1/documents/{id}/review` | Save corrections |
| POST | `/api/v1/documents/{id}/approve` | Approve document |
| GET | `/api/v1/documents/{id}/preview` | Preview |
| GET | `/api/v1/documents/{id}/download` | Download original |
| GET | `/api/v1/documents/{id}/export` | Export |
| POST | `/api/v1/exports/batch` | Batch export |
| GET | `/api/v1/documents/{id}/ocr/{page}` | OCR metadata |
| GET | `/api/v1/documents/{id}/preprocessing/{page}` | Preprocessing metadata |
| GET | `/api/v1/dashboard/stats` | Operational dashboard |
| GET | `/api/v1/analytics` | Operational analytics |
| GET | `/api/v1/evaluation` | Historical evaluation |
| GET | `/api/v1/evaluation/extended` | 50-document evaluation |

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

Historical benchmark:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_dataset.py
.\.venv\Scripts\python.exe backend/evaluate.py
```

Extended benchmark:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_extended_dataset.py
.\.venv\Scripts\python.exe backend/evaluate_extended.py
```

## Limitations and future research

- Rule-based layouts are sensitive to document structure.
- OCR quality depends on source quality and Tesseract language data.
- Complex scanned tables, merged cells and unusual layouts remain difficult.
- Synthetic benchmarks are controlled and repetitive.
- Results are not production-grade real-world guarantees.
- The application is local/single-user and has no authentication or hardened deployment.

Future work could include broader labeled datasets, layout-aware extraction models, multilingual OCR, improved table reconstruction, authentication/access controls and production deployment.

## Author

**Sapna Rathore**  
Artificial Intelligence & Data Science Student  
Terna Engineering College

- GitHub: https://github.com/sapnarathore0810
- LinkedIn: https://www.linkedin.com/in/sapna-rathore

No project license is included without explicit permission.
