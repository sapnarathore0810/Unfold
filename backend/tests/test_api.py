import tempfile
import unittest
from pathlib import Path
import csv
import io
import json
from decimal import Decimal

from openpyxl import load_workbook

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.exporter import build_csv_export, build_json_export, build_xlsx_export


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        root = Path(self.temp_directory.name)
        self.app = create_app(root / "test.db", root / "uploads")
        self.client = TestClient(self.app)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_health_and_invalid_upload(self):
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        invalid = self.client.post(
            "/api/v1/documents",
            files={"file": ("bad.txt", b"bad", "text/plain")},
        )
        self.assertEqual(invalid.status_code, 400)

    def test_upload_duplicate_retrieve_and_export(self):
        sample = Path(__file__).resolve().parents[2] / "samples" / "invoice.pdf"
        content = sample.read_bytes()
        first = self.client.post(
            "/api/v1/documents",
            files={"file": ("invoice.pdf", content, "application/pdf")},
        )
        self.assertEqual(first.status_code, 201)
        document_id = first.json()["id"]
        duplicate = self.client.post(
            "/api/v1/documents",
            files={"file": ("copy.pdf", content, "application/pdf")},
        )
        self.assertEqual(duplicate.status_code, 409)
        detail = self.client.get(f"/api/v1/documents/{document_id}")
        self.assertEqual(detail.status_code, 200)
        exported = self.client.get(
            f"/api/v1/documents/{document_id}/export", params={"format": "json"}
        )
        self.assertEqual(exported.status_code, 200)

    def test_review_validation_approval_and_original_preservation(self):
        sample = Path(__file__).resolve().parents[2] / "samples" / "invoice.pdf"
        upload = self.client.post(
            "/api/v1/documents",
            files={"file": ("invoice.pdf", sample.read_bytes(), "application/pdf")},
        )
        document_id = upload.json()["id"]
        original = upload.json()["original_extraction"]
        bad = self.client.patch(
            f"/api/v1/documents/{document_id}/review",
            json={"corrected_fields": {"unsupported": 1}},
        )
        self.assertEqual(bad.status_code, 422)
        inconsistent = self.client.patch(
            f"/api/v1/documents/{document_id}/review",
            json={"corrected_fields": {"total_amount": "1300.00"}},
        )
        self.assertEqual(inconsistent.status_code, 200)
        inconsistent_detail = inconsistent.json()
        self.assertIn("do not reconcile", " ".join(inconsistent_detail["validation"]["warnings"]).lower())
        self.assertEqual(self.client.post(f"/api/v1/documents/{document_id}/approve").status_code, 400)
        corrected = self.client.patch(
            f"/api/v1/documents/{document_id}/review",
            json={"corrected_fields": {"total_amount": "1180.00"}},
        )
        self.assertEqual(corrected.status_code, 200)
        approved = self.client.post(f"/api/v1/documents/{document_id}/approve")
        self.assertEqual(approved.status_code, 200)
        detail = self.client.get(f"/api/v1/documents/{document_id}").json()
        self.assertEqual(detail["original_extraction"], original)
        edited = self.client.patch(
            f"/api/v1/documents/{document_id}/review",
            json={"corrected_fields": {"total_amount": "1180.00"}},
        )
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json()["review_status"], "not_reviewed")

    def test_export_contents_csv_xlsx_and_formula_protection(self):
        records = [{
            "filename": "ünfold.pdf",
            "document_type": "Invoice",
            "review_status": "not_reviewed",
            "extracted_fields": {
                "vendor_name": "=SUM(1,2)",
                "total_amount": "1180.00",
            },
        }]
        json_export = json.loads(build_json_export(records))
        self.assertEqual(json_export[0]["extracted_fields"]["total_amount"], "1180.00")
        csv_export = build_csv_export(records).decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(csv_export)))
        self.assertEqual(rows[0]["total_amount"], "1180.00")
        self.assertTrue(rows[0]["vendor_name"].startswith("'"))
        xlsx_bytes = build_xlsx_export(records)
        workbook = load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        sheet = workbook.active
        headers = [cell.value for cell in sheet[1]]
        values = dict(zip(headers, [cell.value for cell in sheet[2]]))
        self.assertEqual(Decimal(str(values["total_amount"])), Decimal("1180.00"))
        self.assertTrue(str(values["vendor_name"]).startswith("'"))

    def test_empty_and_real_analytics(self):
        empty = self.client.get("/api/v1/analytics")
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["total_documents"], 0)
        sample = Path(__file__).resolve().parents[2] / "samples" / "invoice.pdf"
        self.client.post(
            "/api/v1/documents",
            files={"file": ("invoice.pdf", sample.read_bytes(), "application/pdf")},
        )
        analytics = self.client.get("/api/v1/analytics")
        self.assertEqual(analytics.status_code, 200)
        self.assertEqual(analytics.json()["total_documents"], 1)
        self.assertEqual(analytics.json()["document_type_counts"]["Invoice"], 1)

    def test_evaluation_report_endpoint(self):
        response = self.client.get("/api/v1/evaluation")
        self.assertIn(response.status_code, (200, 404))
        if response.status_code == 200:
            self.assertIn("dataset_size", response.json())

    def test_extended_evaluation_report_endpoint(self):
        response = self.client.get("/api/v1/evaluation/extended")
        self.assertIn(response.status_code, (200, 404))
        if response.status_code == 200:
            self.assertEqual(response.json()["dataset_size"], 50)

    def test_reprocessing_persists_new_scanned_line_items(self):
        source = Path(__file__).resolve().parents[2] / "data" / "uploads" / "ea9f443bc91a4d879ba4fb30c29e6484.png"
        if not source.exists():
            self.skipTest("Stored document 4 scanned invoice is not present.")
        stored_name = "reprocess-regression.png"
        (Path(self.temp_directory.name) / "uploads").mkdir(exist_ok=True)
        (Path(self.temp_directory.name) / "uploads" / stored_name).write_bytes(source.read_bytes())
        now = "2026-12-27T00:00:00+00:00"
        database = self.app.state.database
        stale = {
            "items": [{
                "description": "Keyboard", "quantity": None, "unit_price": "1500.00",
                "amount": "3000.00",
            }]
        }
        with database.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO documents
                (original_filename,stored_filename,file_size,mime_type,file_hash,
                 upload_timestamp,updated_timestamp,processing_status,original_line_items)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                ("scan.png", stored_name, source.stat().st_size, "image/png",
                 "reprocess-regression", now, now, "needs_review", json.dumps(stale)),
            )
            document_id = cursor.lastrowid
        response = self.client.post(f"/api/v1/documents/{document_id}/reprocess")
        self.assertEqual(response.status_code, 200)
        quantities = {item["description"]: item["quantity"]
                      for item in response.json()["effective_line_items"]["items"]}
        self.assertEqual(quantities["Keyboard"], "2")
        self.assertEqual(quantities["Mouse"], "3")
        self.assertEqual(quantities["Monitor"], "1")


if __name__ == "__main__":
    unittest.main()
