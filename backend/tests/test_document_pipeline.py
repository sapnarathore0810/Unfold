import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.classifier import classify_document
from backend.app.services.document_pipeline import process_document
from backend.app.services.extractor import extract_invoice, normalize_indian_amount
from backend.app.services.ocr_engine import is_ocr_available
from backend.app.services.ocr_normalizer import normalize_structured_ocr_text
from backend.app.services.validator import validate_document


class DocumentPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def create_pdf(self, name, texts):
        path = self.temp_path / name
        document = pymupdf.open()
        for text in texts:
            page = document.new_page()
            page.insert_text((72, 72), text)
        document.save(path)
        document.close()
        return path

    def test_digital_pdf_direct_extraction(self):
        text = ("Tax Invoice Invoice Number INV-100 Vendor ACME Services "
                "Invoice Date 27/12/2026 Subtotal 100.00 Tax 18.00 Total 118.00")
        pdf = self.create_pdf("digital.pdf", [text])
        result = process_document(pdf)
        self.assertEqual(result["metadata"]["page_count"], 1)
        self.assertEqual(result["pages"][0]["processing_method"], "direct_text")
        self.assertIn("Tax Invoice", result["combined_text"])

    def test_multipage_document_processing(self):
        pdf = self.create_pdf("multipage.pdf", ["Page one " * 12, "Page two " * 12])
        result = process_document(pdf)
        self.assertEqual(result["metadata"]["page_count"], 2)
        self.assertEqual([page["page_number"] for page in result["pages"]], [1, 2])

    def test_invoice_classification_and_extraction(self):
        text = ("Tax Invoice\nInvoice Number INV-42\nVendor: ACME Services\n"
                "Invoice Date: 27/12/2026\nSubtotal: INR 1,000.00\n"
                "GST: 180.00\nTotal: INR 1,180.00")
        classification = classify_document(text)
        fields = extract_invoice(text)
        self.assertEqual(classification["document_type"], "Invoice")
        self.assertEqual(fields["invoice_number"], "INV-42")

    def test_receipt_and_general_classification(self):
        receipt = classify_document("Merchant receipt Transaction Date Cashier Thank you")
        general = classify_document("Meeting notes and project discussion.")
        self.assertEqual(receipt["document_type"], "Receipt")
        self.assertEqual(general["document_type"], "General document")

    def test_missing_fields_and_incorrect_totals(self):
        text = "Tax Invoice\nVendor: ACME\nSubtotal: 100\nTax: 18\nTotal: 130"
        fields = extract_invoice(text)
        validation = validate_document("Invoice", fields)
        self.assertTrue(validation["warnings"] or validation["errors"])
        self.assertEqual(str(normalize_indian_amount("1,25,000")), "125000")

    def test_invoice_total_does_not_match_subtotal(self):
        text = (
            "TAX INVOICE\n"
            "Invoice Number: INV-100\n"
            "Vendor: ACME Services\n"
            "Invoice Date: 27/12/2026\n"
            "Subtotal: INR 1,000.00\n"
            "Tax: INR 180.00\n"
            "Total: INR 1,180.00\n"
        )
        fields = extract_invoice(text)
        self.assertEqual(str(fields["subtotal"]), "1000.00")
        self.assertEqual(str(fields["tax_amount"]), "180.00")
        self.assertEqual(str(fields["total_amount"]), "1180.00")

    def test_conservative_ocr_identifier_and_date_normalization(self):
        result = normalize_structured_ocr_text(
            "Invoice Number: INV-1 00\nInvoice Date: 27/1 2/2026"
        )
        self.assertIn("Invoice Number: INV-100", result["normalized_text"])
        self.assertIn("27/12/2026", result["normalized_text"])
        self.assertEqual(result["raw_text"], "Invoice Number: INV-1 00\nInvoice Date: 27/1 2/2026")
        self.assertTrue(result["normalization_warnings"])

    def test_ocr_normalization_preserves_ambiguous_and_invalid_values(self):
        ambiguous = normalize_structured_ocr_text("Invoice Number: ACME 123 45")
        self.assertIn("ACME 123 45", ambiguous["normalized_text"])
        invalid_date = normalize_structured_ocr_text("Invoice Date: 31/02/2026")
        self.assertIn("31/02/2026", invalid_date["normalized_text"])

    def test_legitimate_spaced_identifier_and_correct_formats_are_preserved(self):
        for raw in ("Invoice Number: ABC 123", "Invoice Number: INV-100", "Invoice Date: 27/12/2026"):
            with self.subTest(raw=raw):
                result = normalize_structured_ocr_text(raw)
                self.assertIn(raw.split(": ", 1)[1], result["normalized_text"])

    def test_normalized_ocr_example_extracts_expected_invoice_fields(self):
        normalized = normalize_structured_ocr_text(
            "TAX INVOICE\nInvoice Number: INV-1 00\nInvoice Date: 27/1 2/2026\n"
            "Subtotal: INR 1,000.00\nTax: INR 180.00\nTotal: INR 1,180.00"
        )
        fields = extract_invoice(normalized["normalized_text"])
        self.assertEqual(fields["invoice_number"], "INV-100")
        self.assertEqual(fields["invoice_date"], "2026-12-27")
        self.assertEqual(str(fields["total_amount"]), "1180.00")

    def test_invoice_total_label_variations_and_indian_formatting(self):
        cases = (
            ("Grand Total: INR 1,25,000.50", "125000.50"),
            ("Invoice Total: $2,500.75", "2500.75"),
            ("Total Amount: EUR 3,100.20", "3100.20"),
            ("Amount Payable: GBP 750.10", "750.10"),
        )
        for line, expected in cases:
            with self.subTest(line=line):
                fields = extract_invoice(f"TAX INVOICE\n{line}\n")
                self.assertEqual(str(fields["total_amount"]), expected)

    def test_amount_due_and_outstanding_balance_are_not_invoice_totals(self):
        text = (
            "TAX INVOICE\n"
            "Subtotal: 1000\n"
            "Tax: 180\n"
            "Amount Due: 500\n"
            "Balance Due: 500\n"
        )
        fields = extract_invoice(text)
        self.assertIsNone(fields["total_amount"])

    def test_invalid_file_and_corrupted_pdf(self):
        invalid = self.temp_path / "invalid.bin"
        invalid.write_bytes(b"not a document")
        with self.assertRaises(Exception):
            process_document(invalid)

        corrupt = self.temp_path / "corrupt.pdf"
        corrupt.write_bytes(b"not pdf")
        with self.assertRaises(Exception):
            process_document(corrupt)

    def test_unavailable_ocr_engine_is_handled(self):
        image = np.full((100, 400, 3), 255, dtype=np.uint8)
        cv2.putText(image, "Receipt", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        path = self.temp_path / "sample.png"
        cv2.imwrite(str(path), image)
        result = process_document(path, tesseract_path=str(self.temp_path / "missing-tesseract.exe"))
        self.assertEqual(result["metadata"]["processing_status"], "needs_review")

    @unittest.skipUnless(is_ocr_available(r"C:\Program Files\Tesseract-OCR\tesseract.exe"), "Tesseract unavailable")
    def test_scanned_image_ocr(self):
        image = np.full((120, 500, 3), 255, dtype=np.uint8)
        cv2.putText(image, "Receipt Invoice 123", (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
        path = self.temp_path / "ocr.png"
        cv2.imwrite(str(path), image)
        result = process_document(path)
        self.assertEqual(result["pages"][0]["processing_method"], "ocr")
        self.assertIsNotNone(result["pages"][0]["text"])
        self.assertIn("ocr_image_width", result["pages"][0])
        self.assertIn("ocr_image_height", result["pages"][0])
        self.assertEqual(result["pages"][0]["coordinate_space"], "ocr_input_pixels")


if __name__ == "__main__":
    unittest.main()
