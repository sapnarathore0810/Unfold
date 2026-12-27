import unittest

from backend.app.services.evaluation import cer, wer, edit_distance, field_comparison, classification_metrics
from backend.evaluate_extended import line_item_metrics


class EvaluationTests(unittest.TestCase):
    def test_edit_distance_cases(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance("abc", "abc"), 0)
        self.assertEqual(edit_distance("abc", "ac"), 1)

    def test_cer_and_wer_perfect_and_empty(self):
        self.assertEqual(cer("abc", "abc"), 0)
        self.assertEqual(cer("", ""), 0)
        self.assertIsNone(cer("", "x"))
        self.assertEqual(wer("a b", "a b"), 0)

    def test_field_comparison_missing_and_unexpected(self):
        result = field_comparison(
            {"invoice_number": "INV-1", "total_amount": "100.00", "due_date": None},
            {"invoice_number": "INV-2", "total_amount": "100.00", "vendor_name": "Acme"},
            {"invoice_number", "total_amount"},
        )
        self.assertGreater(result["mismatched"], 0)
        self.assertGreater(result["unexpected"], 0)

    def test_field_numeric_and_date_comparison(self):
        result = field_comparison(
            {"invoice_date": "27/12/2026", "subtotal": "1,000.00"},
            {"invoice_date": "2026-12-27", "subtotal": "1000"},
            {"invoice_date", "subtotal"},
        )
        self.assertEqual(result["correct"], 2)

    def test_classification_and_confusion_matrix(self):
        result = classification_metrics(
            ["Invoice", "Invoice", "Receipt", "General document"],
            ["Invoice", "Receipt", "Receipt", "Invoice"],
            ["Invoice", "Receipt", "General document"],
        )
        self.assertAlmostEqual(result["accuracy"], 0.5)
        self.assertIn("__failed__", result["confusion_matrix"]["Invoice"])

    def test_failed_processing_and_empty_classification(self):
        empty = classification_metrics([], [], ["Invoice", "Receipt", "General document"])
        self.assertIsNone(empty["accuracy"])
        self.assertIsNone(empty["macro_f1"])

    def test_extended_row_matching_missing_duplicate_and_exact(self):
        expected = [{"description": "Keyboard", "quantity": "2", "unit_price": "10", "amount": "20"}]
        missing = line_item_metrics(expected, {"items": []})
        self.assertEqual(missing["missing_rows"], 1)
        exact = line_item_metrics(expected, {"items": [{"description": "Keyboard", "quantity": "2",
                                                       "unit_price": "10", "amount": "20"}]})
        self.assertEqual(exact["exact_row_matches"], 1)
        duplicate = line_item_metrics(expected, {"items": [expected[0], expected[0]]})
        self.assertGreaterEqual(duplicate["unexpected_rows"], 1)


if __name__ == "__main__":
    unittest.main()
