"""Run the 50-document synthetic extended Unfold evaluation."""

import argparse
import importlib.metadata
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.document_pipeline import process_document
from backend.app.services.evaluation import cer, classification_metrics, wer
from backend.app.services.image_processor import load_image, preprocess_image
from backend.app.services.ocr_engine import recognize_image


DEFAULT_REPORT = PROJECT_ROOT / "evaluation" / "evaluation_extended_report.json"


def percentile(values, percentile_value):
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile_value
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = index - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def normalize_field(key, value):
    if value in (None, ""):
        return None
    text = str(value).strip()
    if key in {"subtotal", "tax_amount", "discount", "total_amount", "amount"}:
        return text.replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "")
    if key in {"invoice_date", "due_date", "transaction_date"}:
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
            try:
                from datetime import datetime
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                continue
        return text
    return text


def field_counts(expected, predicted):
    correct = incorrect = missing = unexpected = 0
    per_field = {}
    all_keys = sorted(set(expected) | set(predicted))
    for key in all_keys:
        if key in {"source_method", "gst_number", "discount"}:
            continue
        exp = normalize_field(key, expected.get(key))
        pred = normalize_field(key, predicted.get(key))
        if exp is None and pred is None:
            continue
        if exp is None:
            unexpected += 1
            status = "unexpected"
        elif pred is None:
            missing += 1
            status = "missing"
        elif exp == pred:
            correct += 1
            status = "correct"
        else:
            incorrect += 1
            status = "incorrect"
        per_field.setdefault(key, {"correct": 0, "incorrect": 0, "missing": 0, "unexpected": 0,
                                   "support": 0})
        per_field[key][status] += 1
        per_field[key]["support"] += exp is not None
    for key in per_field:
        total = sum(per_field[key][name] for name in ("correct", "incorrect", "missing", "unexpected"))
        per_field[key]["accuracy"] = per_field[key]["correct"] / total if total else None
    return {"correct": correct, "incorrect": incorrect, "missing": missing,
            "unexpected": unexpected, "per_field": per_field}


def preprocess_method(image, method):
    if method == "original":
        return image
    if method == "grayscale":
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if method == "denoising":
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return cv2.fastNlMeansDenoising(gray, h=10)
    if method == "contrast":
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    if method == "adaptive_threshold":
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 11)
    if method == "existing":
        return preprocess_image(image, grayscale=True, denoise=True, contrast=True, threshold=False)
    raise ValueError(method)


def package_versions():
    names = ["PyMuPDF", "opencv-python-headless", "pytesseract", "Pillow", "numpy",
             "pydantic", "fastapi"]
    versions = {}
    for name in names:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def normalize_numeric(value):
    if value in (None, ""):
        return None
    return str(value).replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "").strip()


def line_item_metrics(expected, predicted):
    expected = expected or []
    predicted = (predicted.get("items", []) if isinstance(predicted, dict) else predicted) or []
    unmatched_expected = list(expected)
    exact_matches = 0
    matched_rows = 0
    for prediction in predicted:
        match_index = None
        for index, reference in enumerate(unmatched_expected):
            if str(prediction.get("description", "")).strip() == str(reference.get("description", "")).strip():
                match_index = index
                break
        if match_index is None:
            continue
        reference = unmatched_expected.pop(match_index)
        description_match = str(prediction.get("description", "")).strip().lower() == str(reference.get("description", "")).strip().lower()
        numeric_match = all(normalize_numeric(prediction.get(key)) == normalize_numeric(reference.get(key))
                            for key in ("quantity", "unit_price", "amount"))
        if description_match and numeric_match:
            exact_matches += 1
        if description_match:
            matched_rows += 1
    tp = matched_rows
    fp = len(predicted) - tp
    fn = len(expected) - tp
    precision = tp / (tp + fp) if tp + fp else (1.0 if not expected else 0.0)
    recall = tp / (tp + fn) if tp + fn else (1.0 if not expected else 0.0)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "expected_rows": len(expected),
        "predicted_rows": len(predicted),
        "matched_rows": tp,
        "exact_row_matches": exact_matches,
        "unexpected_rows": fp,
        "missing_rows": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def preprocessing_benchmark(dataset_dir, gt_dir):
    candidates = sorted(dataset_dir.glob("extended_scanned_*.png"))[:6]
    methods = ("original", "grayscale", "denoising", "contrast", "adaptive_threshold", "existing")
    results = []
    for path in candidates:
        gt = json.loads((gt_dir / f"{path.stem}.json").read_text(encoding="utf-8"))
        image = load_image(path)
        for method in methods:
            started = time.perf_counter()
            try:
                processed = preprocess_method(image, method)
                ocr = recognize_image(processed, page_number=1)
                results.append({
                    "document": path.name,
                    "method": method,
                    "cer": cer(gt["expected_full_text"], ocr["text"].strip()),
                    "wer": wer(gt["expected_full_text"], ocr["text"].strip()),
                    "ocr_confidence": ocr["average_confidence"],
                    "duration_seconds": time.perf_counter() - started,
                })
            except Exception as exc:
                results.append({"document": path.name, "method": method, "error": str(exc),
                                "duration_seconds": time.perf_counter() - started})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(PROJECT_ROOT / "evaluation" / "extended_dataset"))
    parser.add_argument("--ground-truth", default=str(PROJECT_ROOT / "evaluation" / "extended_ground_truth"))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    args = parser.parse_args()

    dataset_dir = Path(args.dataset)
    gt_dir = Path(args.ground_truth)
    manifest = json.loads((gt_dir / "manifest.json").read_text(encoding="utf-8"))
    started_all = time.perf_counter()
    document_results = []
    durations = []
    confidences = []
    actual_categories = []
    predicted_categories = []
    field_totals = {"correct": 0, "incorrect": 0, "missing": 0, "unexpected": 0}
    per_field = {}
    condition_ocr = {}
    methods = {}
    failures = []
    review_count = 0
    line_item_totals = {
        "expected_rows": 0, "predicted_rows": 0, "matched_rows": 0,
        "exact_row_matches": 0, "unexpected_rows": 0, "missing_rows": 0,
    }
    financial_expected = {"valid": 0, "invalid": 0}
    financial_predicted = {"valid": 0, "invalid": 0}
    financial_cases = []

    for filename in manifest:
        gt_path = gt_dir / f"{Path(filename).stem}.json"
        gt = json.loads(gt_path.read_text(encoding="utf-8"))
        condition = gt.get("condition", gt.get("processing_category", "unknown"))
        started = time.perf_counter()
        try:
            result = process_document(dataset_dir / filename)
            status = "success"
            error = None
            duration = time.perf_counter() - started
            durations.append(duration)
            result_category = result["classification"]["document_type"]
            actual_categories.append(gt["document_type"])
            predicted_categories.append(result_category)
            predicted = result["extracted_fields"]
            counts = field_counts(gt.get("expected_structured_fields", {}), predicted)
            for name in field_totals:
                field_totals[name] += counts[name]
            for key, values in counts["per_field"].items():
                target = per_field.setdefault(key, {"correct": 0, "incorrect": 0, "missing": 0,
                                                    "unexpected": 0, "support": 0})
                for name in ("correct", "incorrect", "missing", "unexpected"):
                    target[name] += values[name]
                target["support"] += values["support"]
            for key, values in per_field.items():
                total = sum(values[name] for name in ("correct", "incorrect", "missing", "unexpected"))
                values["accuracy"] = values["correct"] / total if total else None
            if result["validation"]["status"] == "needs_review":
                review_count += 1
            for page in result["pages"]:
                methods[page["processing_method"]] = methods.get(page["processing_method"], 0) + 1
                if page.get("ocr_confidence") is not None:
                    confidences.append(page["ocr_confidence"])
            line_counts = line_item_metrics(
                gt.get("expected_line_items", []),
                result.get("line_items", {}),
            )
            for key in line_item_totals:
                line_item_totals[key] += line_counts[key]
            if gt["document_type"] == "Invoice":
                valid = gt.get("expected_validation", {}).get("financial_valid", True)
                financial_expected["valid" if valid else "invalid"] += 1
                validation_text = " ".join(result["validation"].get("warnings", []) +
                                           result["validation"].get("errors", [])).lower()
                arithmetic_terms = (
                    "do not reconcile",
                    "not reconcile",
                    "inconsistent",
                    "negative",
                    "line item",
                )
                predicted_invalid = any(term in validation_text for term in arithmetic_terms)
                financial_predicted["invalid" if predicted_invalid else "valid"] += 1
                financial_cases.append({
                    "ground_truth_invalid": not valid,
                    "predicted_invalid": predicted_invalid,
                    "validation_warnings": result["validation"].get("warnings", []),
                })
            if any(page["processing_method"] == "ocr" for page in result["pages"]):
                text_cer = cer(gt["expected_full_text"], result["combined_text"])
                text_wer = wer(gt["expected_full_text"], result["combined_text"])
            else:
                text_cer = cer(gt["expected_full_text"], result["combined_text"])
                text_wer = wer(gt["expected_full_text"], result["combined_text"])
            condition_ocr.setdefault(condition, []).append({
                "cer": text_cer, "wer": text_wer,
            })
        except Exception as exc:
            status = "failed"
            error = str(exc)
            duration = time.perf_counter() - started
            durations.append(duration)
            actual_categories.append(gt["document_type"])
            predicted_categories.append("__failed__")
            result_category = "__failed__"
            predicted = {}
            text_cer = None
            text_wer = None
            failures.append({"document": filename, "error": error, "condition": condition})

        document_results.append({
            "document": filename,
            "condition": condition,
            "expected_category": gt["document_type"],
            "predicted_category": result_category,
            "status": status,
            "error": error,
            "cer": text_cer,
            "wer": text_wer,
            "duration_seconds": duration,
            "expected_fields": gt.get("expected_structured_fields", {}),
            "predicted_fields": predicted,
        })

    classification = classification_metrics(actual_categories, predicted_categories,
                                            ["Invoice", "Receipt", "General document"])
    condition_summary = {}
    for condition, values in condition_ocr.items():
        cer_values = [v["cer"] for v in values if v["cer"] is not None]
        wer_values = [v["wer"] for v in values if v["wer"] is not None]
        condition_summary[condition] = {
            "documents": len(values),
            "mean_cer": sum(cer_values) / len(cer_values) if cer_values else None,
            "mean_wer": sum(wer_values) / len(wer_values) if wer_values else None,
        }
    tp = sum(case["ground_truth_invalid"] and case["predicted_invalid"] for case in financial_cases)
    fp = sum(not case["ground_truth_invalid"] and case["predicted_invalid"] for case in financial_cases)
    tn = sum(not case["ground_truth_invalid"] and not case["predicted_invalid"] for case in financial_cases)
    fn = sum(case["ground_truth_invalid"] and not case["predicted_invalid"] for case in financial_cases)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    report = {
        "dataset": "extended-50",
        "dataset_size": len(manifest),
        "dataset_composition": {
            "digital_pdf_invoices": 15,
            "scanned_invoices": 15,
            "receipts": 10,
            "general_documents": 5,
            "multipage_or_mixed_documents": 5,
        },
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "evaluation_duration_seconds": time.perf_counter() - started_all,
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "packages": package_versions(),
        },
        "aggregate_metrics": {
            "classification": classification,
            "field_extraction": {
                "counts": field_totals,
                "accuracy": (
                    field_totals["correct"] /
                    (field_totals["correct"] + field_totals["incorrect"] +
                     field_totals["missing"] + field_totals["unexpected"])
                    if sum(field_totals.values()) else None
                ),
                "per_field": per_field,
            },
            "ocr": {
                "mean_confidence": sum(confidences) / len(confidences) if confidences else None,
                "by_condition": condition_summary,
            },
            "processing": {
                "mean_duration_seconds": sum(durations) / len(durations) if durations else None,
                "median_duration_seconds": statistics.median(durations) if durations else None,
                "p95_duration_seconds": percentile(durations, 0.95),
                "success_count": sum(r["status"] == "success" for r in document_results),
                "failure_count": sum(r["status"] == "failed" for r in document_results),
                "success_rate": sum(r["status"] == "success" for r in document_results) / len(document_results)
                if document_results else None,
                "review_rate": review_count / len(document_results) if document_results else None,
                "method_distribution": methods,
            },
            "line_items": line_item_totals,
            "financial_validation": {
                "ground_truth": financial_expected,
                "predicted": financial_predicted,
                "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
                "precision": precision,
                "recall": recall,
                "f1": f1,
            },
        },
        "documents": document_results,
        "failures": failures,
        "preprocessing_benchmark": preprocessing_benchmark(dataset_dir, gt_dir),
        "limitations": [
            "Synthetic dataset",
            "Controlled layouts",
            "Not a real-world production benchmark",
            "Preprocessing benchmark is a small controlled subset",
        ],
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["aggregate_metrics"], indent=2))
    print(f"Saved extended report to {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
