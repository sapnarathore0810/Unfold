# Unfold Concepts Guide

## FastAPI

FastAPI validates HTTP requests and responses and generates OpenAPI documentation. Routes in this project are grouped by documents, exports, analytics and saved evaluation reports.

## ASGI and async

FastAPI uses ASGI. CPU-heavy processing is moved to worker threads instead of blocking the async event loop.

## PyMuPDF

PyMuPDF reads PDF structure and extracts embedded text or renders pages to images. PDFs are processed in page order.

## OpenCV and Pillow

OpenCV is used for bounded image preprocessing. Pillow is used for synthetic fixture generation and image support.

## Tesseract OCR

Tesseract recognizes text in images. pytesseract connects Python to Tesseract and can provide word boxes and confidence values.

## OCR confidence

Confidence describes OCR word recognition confidence reported by Tesseract. It is not extraction accuracy or a calibrated probability of the final structured result.

## CER and WER

CER counts character-level edits; WER counts word-level edits. Lower values are better. References and hypotheses should use consistent text normalization.

## Pydantic

Pydantic defines typed schemas and validates reviewer corrections. Strict schemas reject unsupported fields.

## SQLite

SQLite provides local persistence for document metadata and JSON processing/review values. Queries should remain parameterized.

## Human-in-the-loop review

The AI result remains original evidence. Reviewers can correct fields, then the backend revalidates and approval is permitted only when blocking checks pass.

## CORS

CORS is enforced in the browser and middleware. It is restricted to local frontend origins in this MVP.

## Formula injection

Untrusted spreadsheet strings beginning with `=`, `+`, `@` or unsafe `-` can be interpreted as formulas. Export code prefixes formula-like strings with a quote to neutralize formulas.

## Synthetic evaluation

A synthetic labelled set enables reproducible implementation checks. Small controlled fixtures do not establish real-world performance or replace representative labelled production data.
