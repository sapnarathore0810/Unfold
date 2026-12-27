"""Unfold REST API routes."""

import hashlib
import json
import mimetypes
import uuid
import threading
import shutil
from functools import partial
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import anyio
import cv2
import numpy as np
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from ..database.database import Database
from ..schemas.document import InvoiceExtraction, ReceiptExtraction
from ..services.document_pipeline import process_document
from ..services.exporter import build_csv_export, build_json_export, build_xlsx_export
from ..services.image_processor import load_image, preprocess_image, render_pdf_page
from ..services.validator import validate_document


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def json_load(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


class ReviewRequest(BaseModel):
    corrected_fields: dict[str, Any]
    line_items: list[dict[str, Any]] | None = None


def create_router(database: Database, upload_dir: Path, max_upload_bytes: int,
                  inspection_dir: Path | None = None) -> APIRouter:
    router = APIRouter()
    upload_dir.mkdir(parents=True, exist_ok=True)
    inspection_dir = inspection_dir or upload_dir.parent / "inspection"
    inspection_dir.mkdir(parents=True, exist_ok=True)
    processing_state_lock = threading.Lock()
    processing_ids: set[int] = set()
    processing_semaphore = threading.Semaphore(2)

    def acquire_processing(document_id: int) -> bool:
        with processing_state_lock:
            if document_id in processing_ids:
                return False
            if not processing_semaphore.acquire(blocking=False):
                raise HTTPException(status_code=503, detail="AI processing capacity is busy.")
            processing_ids.add(document_id)
            return True

    def busy(document_id: int) -> bool:
        with processing_state_lock:
            return document_id in processing_ids

    def release_processing(document_id: int) -> None:
        with processing_state_lock:
            processing_ids.discard(document_id)
        processing_semaphore.release()

    def get_document(document_id: int) -> dict[str, Any]:
        with database.connect() as connection:
            row = connection.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return dict(row)

    def detail(document: dict[str, Any]) -> dict[str, Any]:
        processing = json_load(document["processing_result"], {})
        return {
            "id": document["id"],
            "original_filename": document["original_filename"],
            "file_size": document["file_size"],
            "mime_type": document["mime_type"],
            "upload_timestamp": document["upload_timestamp"],
            "updated_timestamp": document["updated_timestamp"],
            "document_type": document["document_type"],
            "page_count": document["page_count"],
            "processing_status": document["processing_status"],
            "review_status": document["review_status"],
            "processing_duration": document["processing_duration"],
            "ocr_confidence": document["ocr_confidence"],
            "original_extraction": json_load(document["original_extraction"], None),
            "corrected_extraction": json_load(document["corrected_extraction"], None),
            "latest_extraction": json_load(document["latest_extraction"], None),
            "effective_extraction": json_load(
                document["corrected_extraction"] or document["latest_extraction"]
                or document["original_extraction"], None
            ),
            "validation": json_load(document["validation_result"], None),
            "processing_result": processing,
            "safe_error": document["safe_error"],
            "original_line_items": json_load(document["original_line_items"], None),
            "corrected_line_items": json_load(document["corrected_line_items"], None),
            "latest_line_items": json_load(document["latest_line_items"], None),
            "effective_line_items": json_load(
                document["corrected_line_items"] or document["latest_line_items"]
                or document["original_line_items"], None
            ),
        }

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "application": "Unfold", "version": "1"}

    @router.post("/documents", status_code=201)
    async def upload_document(file: UploadFile = File(...)) -> dict[str, Any]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required.")
        suffix = Path(file.filename).suffix.lower()
        if suffix not in {".pdf", ".jpg", ".jpeg", ".png"}:
            raise HTTPException(status_code=400, detail="Unsupported file type.")
        content = await file.read(max_upload_bytes + 1)
        if len(content) > max_upload_bytes:
            raise HTTPException(status_code=413, detail="Document exceeds upload size limit.")
        if suffix == ".pdf" and not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="Invalid PDF content.")
        if suffix in {".jpg", ".jpeg", ".png"}:
            if suffix == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
                raise HTTPException(status_code=400, detail="Invalid PNG content.")
            if suffix in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8"):
                raise HTTPException(status_code=400, detail="Invalid JPEG content.")

        file_hash = hashlib.sha256(content).hexdigest()
        with database.connect() as connection:
            existing = connection.execute(
                "SELECT id FROM documents WHERE file_hash = ?", (file_hash,)
            ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Duplicate document; existing document ID {existing['id']}.")

        stored_filename = f"{uuid.uuid4().hex}{suffix}"
        stored_path = upload_dir / stored_filename
        stored_path.write_bytes(content)
        mime_type = mimetypes.guess_type(file.filename)[0] or "application/octet-stream"
        now = utc_now()
        with database.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO documents
                (original_filename, stored_filename, file_size, mime_type, file_hash,
                 upload_timestamp, updated_timestamp, processing_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'processing')""",
                (Path(file.filename).name, stored_filename, len(content), mime_type, file_hash, now, now),
            )
            document_id = cursor.lastrowid
        acquired = False
        try:
            acquired = acquire_processing(document_id)
            if not acquired:
                raise HTTPException(status_code=409, detail="Document is already being processed.")
            result = await anyio.to_thread.run_sync(
                partial(process_document, stored_path,
                        inspection_dir=inspection_dir,
                        inspection_key=stored_filename)
            )
            processing = result
            page_conf = [p.get("ocr_confidence") for p in processing["pages"]]
            available_conf = [v for v in page_conf if v is not None]
            confidence = sum(available_conf) / len(available_conf) if available_conf else None
            classification = processing["classification"]
            validation = processing["validation"]
            now = utc_now()
            with database.connect() as connection:
                connection.execute(
                    """UPDATE documents SET document_type=?, page_count=?, processing_status=?,
                    processing_duration=?, ocr_confidence=?, original_text=?, original_extraction=COALESCE(original_extraction, ?),
                    latest_extraction=?,
                    validation_result=?, processing_result=?, original_line_items=COALESCE(original_line_items, ?),
                    latest_line_items=?,
                    updated_timestamp=?, safe_error=NULL
                    WHERE id=?""",
                    (classification["document_type"], processing["metadata"]["page_count"],
                     validation["status"], processing["metadata"]["overall_duration_seconds"], confidence,
                     processing["combined_text"], json.dumps(processing["extracted_fields"]),
                     json.dumps(processing["extracted_fields"]),
                     json.dumps(validation), json.dumps(processing),
                     json.dumps(processing.get("line_items", {})),
                     json.dumps(processing.get("line_items", {})), now, document_id),
                )
        except HTTPException:
            raise
        except Exception as exc:
            now = utc_now()
            with database.connect() as connection:
                connection.execute(
                    """UPDATE documents SET processing_status='failed', safe_error=?, updated_timestamp=?
                    WHERE id=?""",
                    (str(exc)[:500], now, document_id),
                )
        finally:
            if acquired:
                release_processing(document_id)
        return detail(get_document(document_id))

    @router.get("/documents")
    def list_documents(
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        search: str | None = None,
        document_type: str | None = None,
        processing_status: str | None = None,
        review_status: str | None = None,
    ) -> dict[str, Any]:
        clauses = []
        params: list[Any] = []
        if search:
            clauses.append("original_filename LIKE ?")
            params.append(f"%{search}%")
        for column, value in (
            ("document_type", document_type),
            ("processing_status", processing_status),
            ("review_status", review_status),
        ):
            if value:
                clauses.append(f"{column} = ?")
                params.append(value)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with database.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM documents" + where, params).fetchone()[0]
            rows = connection.execute(
                "SELECT * FROM documents" + where + " ORDER BY upload_timestamp DESC LIMIT ? OFFSET ?",
                params + [page_size, (page - 1) * page_size],
            ).fetchall()
        items = [{
            "id": r["id"], "original_filename": r["original_filename"],
            "document_type": r["document_type"], "page_count": r["page_count"],
            "processing_status": r["processing_status"], "review_status": r["review_status"],
            "upload_timestamp": r["upload_timestamp"], "processing_duration": r["processing_duration"],
        } for r in rows]
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @router.get("/documents/{document_id}")
    def document_detail(document_id: int) -> dict[str, Any]:
        return detail(get_document(document_id))

    @router.delete("/documents/{document_id}", status_code=204)
    def delete_document(document_id: int) -> Response:
        if busy(document_id):
            raise HTTPException(status_code=409, detail="Document is currently being processed.")
        document = get_document(document_id)
        path = upload_dir / document["stored_filename"]
        if path.exists():
            path.unlink()
        derived = inspection_dir / document["stored_filename"]
        if derived.exists():
            shutil.rmtree(derived)
        with database.connect() as connection:
            connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        return Response(status_code=204)

    @router.get("/documents/{document_id}/preview")
    def preview_document(document_id: int) -> FileResponse:
        document = get_document(document_id)
        path = upload_dir / document["stored_filename"]
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored document not found.")
        return FileResponse(path, media_type=document["mime_type"])

    @router.get("/documents/{document_id}/download")
    def download_document(document_id: int) -> FileResponse:
        document = get_document(document_id)
        path = upload_dir / document["stored_filename"]
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored document not found.")
        return FileResponse(path, filename=document["original_filename"])

    @router.get("/documents/{document_id}/ocr/{page_number}")
    def ocr_inspection(document_id: int, page_number: int) -> dict[str, Any]:
        document = get_document(document_id)
        processing = json_load(document["processing_result"], {})
        page = next((p for p in processing.get("pages", [])
                     if p.get("page_number") == page_number), None)
        if page is None:
            raise HTTPException(status_code=404, detail="Page not found.")
        if page.get("processing_method") != "ocr":
            raise HTTPException(status_code=409, detail="Page did not use OCR.")
        image_path = inspection_dir / document["stored_filename"] / f"ocr_page_{page_number}.png"
        if not image_path.exists():
            raise HTTPException(status_code=404, detail="OCR inspection image unavailable.")
        return {
            "page_number": page_number,
            "image_width": page.get("ocr_image_width"),
            "image_height": page.get("ocr_image_height"),
            "coordinate_space": page.get("coordinate_space"),
            "bounding_boxes": page.get("bounding_boxes", []),
            "image_url": f"/api/v1/documents/{document_id}/ocr/{page_number}/image",
        }

    @router.get("/documents/{document_id}/ocr/{page_number}/image")
    def ocr_inspection_image(document_id: int, page_number: int) -> FileResponse:
        document = get_document(document_id)
        if page_number < 1:
            raise HTTPException(status_code=404, detail="Page not found.")
        image_path = inspection_dir / document["stored_filename"] / f"ocr_page_{page_number}.png"
        if not image_path.exists():
            raise HTTPException(status_code=404, detail="OCR inspection image unavailable.")
        return FileResponse(image_path, media_type="image/png")

    @router.get("/documents/{document_id}/preprocessing/{page_number}")
    def preprocessing_inspection(document_id: int, page_number: int) -> dict[str, Any]:
        document = get_document(document_id)
        source_path = upload_dir / document["stored_filename"]
        if page_number < 1:
            raise HTTPException(status_code=404, detail="Page not found.")
        try:
            if source_path.suffix.lower() == ".pdf":
                original = render_pdf_page(source_path, page_number - 1)
            else:
                original = load_image(source_path)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Preview could not be generated: {exc}") from exc
        cache = inspection_dir / document["stored_filename"] / "preprocessing"
        cache.mkdir(parents=True, exist_ok=True)
        gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        contrast = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(denoised)
        threshold = cv2.adaptiveThreshold(
            contrast, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 11,
        )
        variants = {
            "original": original,
            "grayscale": cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR),
            "denoise": cv2.cvt2 if False else cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR),
            "contrast": cv2.cvtColor(contrast, cv2.COLOR_GRAY2BGR),
            "adaptive_threshold": cv2.cvtColor(threshold, cv2.COLOR_GRAY2BGR),
            "actual_ocr_input": preprocess_image(original, grayscale=True, denoise=True,
                                                 contrast=True, threshold=False),
        }
        for name, image in variants.items():
            cv2.imwrite(str(cache / f"{page_number}_{name}.png"), image)
        height, width = original.shape[:2]
        return {
            "page_number": page_number,
            "width": width,
            "height": height,
            "variants": [
                {
                    "name": name,
                    "url": f"/api/v1/documents/{document_id}/preprocessing/{page_number}/image/{name}",
                }
                for name in variants
            ],
        }

    @router.get("/documents/{document_id}/preprocessing/{page_number}/image/{name}")
    def preprocessing_image(document_id: int, page_number: int, name: str) -> FileResponse:
        if name not in {"original", "grayscale", "denoise", "contrast",
                        "adaptive_threshold", "actual_ocr_input"}:
            raise HTTPException(status_code=404, detail="Unknown preprocessing preview.")
        document = get_document(document_id)
        path = inspection_dir / document["stored_filename"] / "preprocessing" / f"{page_number}_{name}.png"
        if not path.exists():
            raise HTTPException(status_code=404, detail="Preprocessing preview unavailable.")
        return FileResponse(path, media_type="image/png")

    @router.post("/documents/{document_id}/reprocess")
    def reprocess_document(document_id: int) -> dict[str, Any]:
        if busy(document_id):
            raise HTTPException(status_code=409, detail="Document is already being processed.")
        document = get_document(document_id)
        path = upload_dir / document["stored_filename"]
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored document not found.")
        acquired = False
        try:
            acquired = acquire_processing(document_id)
            if not acquired:
                raise HTTPException(status_code=409, detail="Document is already being processed.")
            result = process_document(path, inspection_dir=inspection_dir,
                                     inspection_key=document["stored_filename"])
            page_conf = [page.get("ocr_confidence") for page in result["pages"]]
            available_conf = [value for value in page_conf if value is not None]
            confidence = sum(available_conf) / len(available_conf) if available_conf else None
            now = utc_now()
            with database.connect() as connection:
                connection.execute(
                    """UPDATE documents SET document_type=?, page_count=?, processing_status=?,
                    processing_duration=?, ocr_confidence=?, original_text=?, original_extraction=COALESCE(original_extraction, ?),
                    latest_extraction=?,
                    validation_result=?, processing_result=?,
                    original_line_items=COALESCE(original_line_items, ?),
                    latest_line_items=?,
                    updated_timestamp=?, safe_error=NULL
                    WHERE id=?""",
                    (result["classification"]["document_type"], result["metadata"]["page_count"],
                     result["validation"]["status"], result["metadata"]["overall_duration_seconds"], confidence,
                     result["combined_text"], json.dumps(result["extracted_fields"]),
                     json.dumps(result["extracted_fields"]),
                     json.dumps(result["validation"]), json.dumps(result),
                     json.dumps(result.get("line_items", {})),
                     json.dumps(result.get("line_items", {})), now, document_id),
                )
        except HTTPException:
            raise
        except Exception as exc:
            now = utc_now()
            with database.connect() as connection:
                connection.execute(
                    "UPDATE documents SET processing_status='failed', safe_error=?, updated_timestamp=? WHERE id=?",
                    (str(exc)[:500], now, document_id),
                )
        finally:
            if acquired:
                release_processing(document_id)
        return detail(get_document(document_id))

    @router.patch("/documents/{document_id}/review")
    def review_document(document_id: int, request: ReviewRequest) -> dict[str, Any]:
        if busy(document_id):
            raise HTTPException(status_code=409, detail="Document is currently being processed.")
        document = get_document(document_id)
        effective = json_load(document["corrected_extraction"], None)
        if effective is None:
            effective = json_load(document["latest_extraction"], None)
        if effective is None:
            effective = json_load(document["original_extraction"], {})
        merged = dict(effective or {})
        merged.update(request.corrected_fields)
        try:
            if document["document_type"] == "Invoice":
                validated_model = InvoiceExtraction.model_validate(merged)
                validated = validated_model.model_dump(mode="python", exclude_none=True)
                stored = validated_model.model_dump(mode="json", exclude_none=True)
            elif document["document_type"] == "Receipt":
                validated_model = ReceiptExtraction.model_validate(merged)
                validated = validated_model.model_dump(mode="python", exclude_none=True)
                stored = validated_model.model_dump(mode="json", exclude_none=True)
            else:
                raise HTTPException(status_code=400, detail="Corrections are not supported for this document type.")
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Invalid corrected fields: {exc}") from exc
        validation = validate_document(document["document_type"], validated)
        now = utc_now()
        review_status = "not_reviewed" if document["review_status"] == "approved" else "reviewed"
        with database.connect() as connection:
            connection.execute(
                """UPDATE documents SET corrected_extraction=?, validation_result=?,
                corrected_line_items=?, review_status=?, updated_timestamp=? WHERE id=?""",
                (json.dumps(stored), json.dumps(validation),
                 json.dumps(request.line_items) if request.line_items is not None else None,
                 review_status, now, document_id),
            )
        return detail(get_document(document_id))

    @router.post("/documents/{document_id}/approve")
    def approve_document(document_id: int) -> dict[str, Any]:
        if busy(document_id):
            raise HTTPException(status_code=409, detail="Document is currently being processed.")
        document = get_document(document_id)
        validation = json_load(document["validation_result"], {})
        if validation.get("errors"):
            raise HTTPException(status_code=400, detail="Blocking validation errors remain.")
        blocking_warnings = (
            "do not reconcile",
            "incorrect",
            "inconsistent",
            "vendor name is missing",
            "merchant name is missing",
        )
        warnings = "\n".join(validation.get("warnings", [])).lower()
        if any(term in warnings for term in blocking_warnings):
            raise HTTPException(status_code=400, detail="Blocking validation warnings remain.")
        if not document["corrected_extraction"] and not document["latest_extraction"] and not document["original_extraction"]:
            raise HTTPException(status_code=400, detail="Document has no extracted fields.")
        now = utc_now()
        with database.connect() as connection:
            connection.execute(
                "UPDATE documents SET review_status='approved', updated_timestamp=? WHERE id=?",
                (now, document_id),
            )
        return detail(get_document(document_id))

    def export_record(document: dict[str, Any]) -> dict[str, Any]:
        extracted = json_load(
            document["corrected_extraction"] or document["latest_extraction"]
            or document["original_extraction"], {}
        )
        line_items_value = json_load(
            document["corrected_line_items"] or document["latest_line_items"]
            or document["original_line_items"], []
        )
        effective_line_items = (
            line_items_value.get("items", [])
            if isinstance(line_items_value, dict) else line_items_value
        )
        return {
            "filename": document["original_filename"],
            "document_type": document["document_type"],
            "review_status": document["review_status"],
            "extracted_fields": extracted,
            "line_items": effective_line_items,
        }

    @router.get("/documents/{document_id}/export")
    def export_document(document_id: int, format: str = "json") -> Response:
        record = export_record(get_document(document_id))
        return export_response([record], format, f"unfold-document-{document_id}")

    def export_response(records: list[dict[str, Any]], format: str, filename: str) -> Response:
        format = format.lower()
        if format == "json":
            return Response(build_json_export(records), media_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{filename}.json"'})
        if format == "csv":
            return Response(build_csv_export(records), media_type="text/csv",
                            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'})
        if format in {"xlsx", "excel"}:
            return Response(build_xlsx_export(records),
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'})
        raise HTTPException(status_code=400, detail="format must be json, csv or xlsx.")

    @router.post("/exports/batch")
    def batch_export(payload: dict[str, Any]) -> Response:
        ids = payload.get("document_ids", [])
        format = str(payload.get("format", "json"))
        records = [export_record(get_document(int(document_id))) for document_id in ids]
        return export_response(records, format, "unfold-documents")

    @router.get("/dashboard/stats")
    def dashboard_stats() -> dict[str, Any]:
        with database.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            status_counts = {row[0]: row[1] for row in connection.execute(
                "SELECT processing_status, COUNT(*) FROM documents GROUP BY processing_status"
            ).fetchall()}
            review_counts = {row[0]: row[1] for row in connection.execute(
                "SELECT review_status, COUNT(*) FROM documents GROUP BY review_status"
            ).fetchall()}
            type_counts = {row[0]: row[1] for row in connection.execute(
                "SELECT document_type, COUNT(*) FROM documents WHERE document_type IS NOT NULL GROUP BY document_type"
            ).fetchall()}
            duration = connection.execute(
                "SELECT AVG(processing_duration) FROM documents WHERE processing_duration IS NOT NULL"
            ).fetchone()[0]
            confidence = connection.execute(
                "SELECT AVG(ocr_confidence) FROM documents WHERE ocr_confidence IS NOT NULL"
            ).fetchone()[0]
        return {
            "total_documents": total,
            "processing_status_counts": status_counts,
            "review_status_counts": review_counts,
            "document_type_counts": type_counts,
            "average_processing_duration": duration,
            "average_ocr_confidence": confidence,
        }

    @router.get("/analytics")
    def analytics() -> dict[str, Any]:
        with database.connect() as connection:
            trends = [
                {"date": row[0], "count": row[1]}
                for row in connection.execute(
                    """SELECT substr(upload_timestamp, 1, 10) AS upload_date, COUNT(*)
                    FROM documents GROUP BY upload_date ORDER BY upload_date DESC"""
                ).fetchall()
            ]
            recent = [
                {
                    "id": row[0],
                    "filename": row[1],
                    "document_type": row[2],
                    "processing_status": row[3],
                    "review_status": row[4],
                    "upload_timestamp": row[5],
                }
                for row in connection.execute(
                    """SELECT id, original_filename, document_type, processing_status,
                    review_status, upload_timestamp FROM documents
                    ORDER BY upload_timestamp DESC LIMIT 10"""
                ).fetchall()
            ]
            processing_methods: dict[str, int] = {}
            warning_count = 0
            rows = connection.execute(
                "SELECT processing_result, validation_result FROM documents"
            ).fetchall()
            for processing_value, validation_value in rows:
                processing = json_load(processing_value, {})
                for page in processing.get("pages", []):
                    method = page.get("processing_method", "unknown")
                    processing_methods[method] = processing_methods.get(method, 0) + 1
                validation = json_load(validation_value, {})
                warning_count += len(validation.get("warnings", []))
        stats = dashboard_stats()
        stats.update({
            "processing_trends": trends,
            "processing_method_distribution": processing_methods,
            "validation_warning_count": warning_count,
            "recent_document_activity": recent,
        })
        return stats

    return router
