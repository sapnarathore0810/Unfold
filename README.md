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

**Initialization only.** The folder structure and project documentation are present. OCR, PDF processing, APIs, database implementation, React setup, processing results and dummy functionality are not included.
