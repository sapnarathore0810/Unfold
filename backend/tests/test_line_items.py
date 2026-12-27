import unittest
from pathlib import Path
import cv2
import pytesseract

from backend.app.services.line_items import extract_line_items, extract_pdf_line_items
from backend.app.services.validator import validate_line_items


class LineItemTests(unittest.TestCase):
    def test_header_and_row_detection(self):
        text = (
            "Description Qty Unit Price Amount\n"
            "Consulting 2 500.00 1,000.00\n"
            "Support 1 180.00 180.00\n"
            "Subtotal 1,180.00\n"
        )
        result = extract_line_items(text)
        self.assertGreaterEqual(len(result["items"]), 1)

    def test_no_reliable_table(self):
        result = extract_line_items("Invoice\nVendor: ACME\nTotal: 100")
        self.assertEqual(result["items"], [])
        self.assertIn("No reliable", result["explanation"])

    def test_missing_quantity_column_is_not_invented(self):
        text = "Description Unit Price Amount\nProduct A INR 100.00 100.00"
        result = extract_line_items(text)
        if result["items"]:
            self.assertIsNone(result["items"][0]["quantity"])

    def test_line_item_financial_consistency(self):
        warnings = validate_line_items(
            {"items": [{"quantity": "2", "unit_price": "50", "amount": "120"}],
             "complete_table": True},
            {"subtotal": "120"},
        )
        self.assertTrue(any("do not reconcile" in warning for warning in warnings))

    def test_uploaded_multi_item_synthetic_pdf(self):
        pdf = (Path(__file__).resolve().parents[2] / "data" / "uploads"
               / "c33c9b159dff40c6bf62461e4d84c611.pdf")
        if not pdf.exists():
            self.skipTest("Uploaded synthetic sample is not present.")
        result = extract_pdf_line_items(str(pdf))
        products = {item["description"]: item for item in result["items"]}
        self.assertEqual(products["Keyboard"]["quantity"], "2")
        self.assertEqual(products["Keyboard"]["unit_price"], "1500.00")
        self.assertEqual(products["Keyboard"]["amount"], "3000.00")
        self.assertEqual(products["Mouse"]["amount"], "2400.00")
        self.assertEqual(products["Monitor"]["amount"], "12000.00")

    def test_stored_scanned_multi_item_invoice(self):
        image = Path(__file__).resolve().parents[2] / "data" / "uploads" / "ea9f443bc91a4d879ba4fb30c29e6484.png"
        if not image.exists():
            self.skipTest("Stored scanned invoice is not present.")
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        source = cv2.imread(str(image))
        data = pytesseract.image_to_data(source, lang="eng", output_type=pytesseract.Output.DICT)
        boxes = []
        for index, text in enumerate(data["text"]):
            if str(text).strip():
                boxes.append({
                    "text": str(text),
                    "left": int(data["left"][index]),
                    "top": int(data["top"][index]),
                    "width": int(data["width"][index]),
                    "height": int(data["height"][index]),
                    "confidence": float(data["conf"][index]),
                })
        from backend.app.services.line_items import extract_ocr_line_items
        result = extract_ocr_line_items(boxes)
        products = {item["description"]: item for item in result["items"]}
        self.assertEqual(products["Keyboard"]["quantity"], "2")
        self.assertEqual(products["Mouse"]["quantity"], "3")
        self.assertEqual(products["Monitor"]["quantity"], "1")


if __name__ == "__main__":
    unittest.main()
