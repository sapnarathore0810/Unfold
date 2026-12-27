# Unfold Backend API Contract

Base URL: `http://127.0.0.1:8000`

API prefix: `/api/v1`

Swagger: `/docs`

## Health

`GET /api/v1/health`

Response: `{"status":"ok","application":"Unfold","version":"1"}`

## Upload document

`POST /api/v1/documents`

Multipart field name: `file`.

Allowed extensions/content: PDF, JPG, JPEG, PNG. Maximum upload size is configurable (default 25 MB).

Success: `201` and the document detail structure below.

Errors:

- `400`: missing/unsupported/invalid file
- `413`: upload too large
- `409`: duplicate hash; detail includes the existing document ID

## List documents

`GET /api/v1/documents`

Parameters: `page` (default 1), `page_size` (default 20, maximum 100), `search`, `document_type`, `processing_status`, `review_status`.

Response:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

List items include ID, filename, document type, page count, processing status, review status, upload timestamp and processing duration.

## Document detail

`GET /api/v1/documents/{document_id}`

Important fields:

- `original_extraction`: first AI-generated extraction.
- `corrected_extraction`: latest reviewer correction, or `null`.
- `processing_result`: detailed pipeline result.
- `validation`: current validation warnings/errors/status.
- `processing_status` and `review_status`.
- `ocr_confidence`, `processing_duration`, `page_count`.

The pipeline page objects contain `page_number`, `text`, `character_count`, `processing_method`, `ocr_may_be_required`, `ocr_confidence` and `bounding_boxes`. OCR bounding boxes contain `text`, `left`, `top`, `width`, `height`, `confidence` and `page_number`. Coordinates are Tesseract image-page coordinates; image dimensions are not currently stored in the API detail.

## Preview and download

- `GET /api/v1/documents/{document_id}/preview`: inline managed file response.
- `GET /api/v1/documents/{document_id}/download`: attachment using the original filename.

Errors: `404` if the document or managed file is missing.

## Delete

`DELETE /api/v1/documents/{document_id}` returns `204`.

`409` is returned if the document is being processed.

## Reprocess

`POST /api/v1/documents/{document_id}/reprocess`

Returns document detail. `409` is returned for an already active document; capacity exhaustion returns `503`.

## Human review

`PATCH /api/v1/documents/{document_id}/review`

Partial corrections are merged with the existing effective fields. Request:

```json
{"corrected_fields":{"total_amount":"1180.00"}}
```

The fields are validated with the document category's strict Pydantic schema. Unsupported fields and invalid field types return `422`. Successful review updates corrected fields and validation and returns document detail.

Editing an approved document resets its review status to `not_reviewed`.

## Approve

`POST /api/v1/documents/{document_id}/approve`

Returns document detail with `review_status: "approved"`.

Blocking `errors` or configured blocking warnings return `400`. Unresolved financial inconsistencies are blocking; non-blocking review warnings may be returned for review.

## Exports

`GET /api/v1/documents/{document_id}/export?format=json|csv|xlsx`

Exports use corrected fields when present and otherwise original extraction.

Batch:

`POST /api/v1/exports/batch`

```json
{"document_ids":[1,2],"format":"xlsx"}
```

Supported formats: `json`, `csv`, `xlsx` (and `excel` alias). Responses are downloads with appropriate content types and filenames.

## Dashboard

`GET /api/v1/dashboard/stats`

Returns real database counts and averages:

- `total_documents`
- `processing_status_counts`
- `review_status_counts`
- `document_type_counts`
- `average_processing_duration`
- `average_ocr_confidence`

## Analytics

`GET /api/v1/analytics`

Extends dashboard statistics with:

- `processing_trends`
- `processing_method_distribution`
- `validation_warning_count`
- `recent_document_activity`

Empty databases return zero-valued counts/maps and null averages where applicable.

## Processing conflicts

The MVP allows two AI-processing operations concurrently. The same document cannot be processed/reprocessed simultaneously.

- `409`: same document busy or operation not permitted while processing.
- `503`: global AI processing capacity busy.

## OCR and preprocessing inspection

- `GET /api/v1/documents/{document_id}/ocr/{page_number}`: OCR page metadata, dimensions, coordinate space and boxes.
- `GET /api/v1/documents/{document_id}/ocr/{page_number}/image`: private exact OCR-input PNG.
- `GET /api/v1/documents/{document_id}/preprocessing/{page_number}`: generated preview metadata and variant URLs.
- `GET /api/v1/documents/{document_id}/preprocessing/{page_number}/image/{name}`: private preview; names are `original`, `grayscale`, `denoise`, `contrast`, `adaptive_threshold`, `actual_ocr_input`.

These routes are document-scoped and reject missing/unrelated pages. Older records without OCR dimensions return an unavailable state.

Invoice details include `line_items` in processing output and exports. Review requests may include `line_items` alongside `corrected_fields`; automatic and corrected line items are stored separately.
