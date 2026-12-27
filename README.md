# Unfold — Intelligent Document Processing Platform

Unfold is a modular platform for processing digital PDFs, scanned documents, and images. It is intended to combine OCR, document classification, structured information extraction, data validation, human review, and export workflows in a professional engineering application.

## Overview

The platform will accept document uploads, transform source files into usable text and structured representations, classify and extract relevant fields, validate results, route uncertain cases to human reviewers, and export approved data in machine-readable formats.

## Objectives

- Reduce manual document processing effort.
- Support both digital and scanned document sources.
- Produce traceable, structured extraction results.
- Integrate confidence and validation checks into review workflows.
- Keep processing components modular and replaceable.
- Provide a clear backend and frontend foundation for incremental development.

## Planned Features

The following capabilities are planned and are not yet implemented:

- Digital PDF and scanned document ingestion.
- OCR for documents and images with Tesseract.
- PDF, image preprocessing and layout-oriented processing.
- Document classification.
- Configurable structured information extraction.
- Validation rules and structured-data quality checks.
- Human review and correction workflows.
- Status tracking and processing audit information.
- Excel and Pandas-based exports.
- FastAPI endpoints for upload, processing, review and export operations.
- React and Tailwind CSS user interface.
- SQLite persistence.

## Implemented Features

At this initial stage, no application features are implemented. The repository contains only the initial project structure and documentation.

## Technology Stack

- Python 3.10
- PyMuPDF
- OpenCV
- Tesseract OCR and pytesseract
- FastAPI
- Pydantic
- SQLite
- React
- Tailwind CSS
- Pandas
- OpenPyXL
- Pytest

## Development Environment

The project is designed for Windows 11 development with an existing activated Python virtual environment. Package dependencies and application initialization will be introduced incrementally.

## Architecture Guide

- `backend/app/`: Backend application package.
- `backend/app/services/`: Processing and domain service modules.
- `backend/app/schemas/`: Pydantic request, response and domain schemas.
- `backend/app/api/`: API route and application interface modules.
- `backend/app/database/`: Database configuration and persistence modules.
- `backend/app/utils/`: Shared small utility modules.
- `backend/tests/`: Backend automated tests.
- `frontend/`: Reserved for the future React application.
- `data/uploads/`: Safe placeholder for uploaded documents; runtime uploads are not tracked.
- `data/exports/`: Safe placeholder for generated exports; runtime exports are not tracked.
- `samples/`: Optional non-sensitive sample documents or fixtures.
- `docs/`: Project documentation.
- `backend/requirements.txt`: Initial dependency manifest; dependencies are intentionally added incrementally.

## Current Development Status

The initial structure, document pipeline and local FastAPI/SQLite backend are implemented. React frontend development is not yet included.

## Backend status

The Python document pipeline and local FastAPI backend are implemented. SQLite runtime data is stored at `data/unfold.db`; uploads are managed in `data/uploads/`.

### Setup

Activate the existing virtual environment and install the documented dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Tesseract OCR must be installed separately on Windows. The default executable is `C:\Program Files\Tesseract-OCR\tesseract.exe`.

### Start the backend

Bind explicitly to local development interfaces:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Swagger documentation is available at `http://127.0.0.1:8000/docs`.

### Core API contract

- `GET /api/v1/health`
- `POST /api/v1/documents`
- `GET /api/v1/documents`
- `GET /api/v1/documents/{document_id}`
- `DELETE /api/v1/documents/{document_id}`
- `GET /api/v1/documents/{document_id}/preview`
- `GET /api/v1/documents/{document_id}/download`
- `POST /api/v1/documents/{document_id}/reprocess`
- `PATCH /api/v1/documents/{document_id}/review`
- `POST /api/v1/documents/{document_id}/approve`
- `GET /api/v1/documents/{document_id}/export?format=json|csv|xlsx`
- `POST /api/v1/exports/batch`
- `GET /api/v1/dashboard/stats`
- `GET /api/v1/analytics`

Upload example:

```powershell
curl.exe -F "file=@samples/invoice.pdf" http://127.0.0.1:8000/api/v1/documents
```
