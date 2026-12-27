"""Run the synthetic labelled Unfold evaluation."""

import argparse
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
import sys
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.document_pipeline import process_document
from backend.app.services.evaluation import cer, classification_metrics, field_comparison, wer
from backend.app.services.image_processor import load_image, preprocess_image
from backend.app.services.ocr_engine import recognize_image


DEFAULT_REPORT = PROJECT_ROOT / "evaluation" / "evaluation_report.json"


def preprocess_benchmark(image: np.ndarray, method: str) -> np.ndarray:
    if method == "original":
        return image
    if method == "grayscale":
        return cv2.cvt2 if False else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if method == "existing":
        return preprocess_image(image, grayscale=True, denoise=True, contrast=True, threshold=False)
    if method == "adaptive_threshold":
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 11)
    raise ValueError(method)


def benchmark_scanned(dataset_dir: Path, ground_truth_dir: Path) -> list[dict]:
    results = []
    scanned = sorted(dataset_dir.glob("scanned_*.png"))
    for path in scanned[:2]:
        ground_truth = json.loads((ground_truth_dir / f"{path.stem}.json").read_text(encoding="utf-8"))
        image = load_image(path)
        for method in ("original", "grayscale", "existing", "adaptive_threshold"):
            started = time.perf_counter()
            try:
                processed = preprocess_benchmark(image, method)
                ocr = recognize_image(processed, page_number=1)
                result_text = ocr["text"].strip()
                duration = time.perf_counter() - started
                results.append({
                    "document": path.name,
                    "method": method,
                    "cer": cer(ground_truth["expected_full_text"], result_text),
                    "wer": wer(ground_truth["expected_full_text"], result_text),
                    "ocr_confidence": ocr["average_confidence"],
                    "duration_seconds": duration,
                })
            except Exception as exc:
                results.append({
                    "document": path.name,
                    "method": method,
                    "error": str(exc),
                    "cer": None,
                    "wer": None,
                    "duration_seconds": time.perf_counter() - started,
                })
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(PROJECT_ROOT / "evaluation" / "dataset"))
    parser.add_argument("--ground-truth", default=str(PROJECT_ROOT / "evaluation" / "ground_truth"))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    args = parser.parse_args()

    dataset_dir = Path(args.dataset)
    gt_dir = Path(args.ground_truth)
    manifest_path = gt_dir / "manifest.json"
    if not manifest_path.exists():
        print("Ground truth manifest not found. Run evaluation/generate_dataset.py first.")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    started = time.perf_counter()
    document_results = []
    actual_categories, predicted_categories = [], []
    durations, confidences = [], []
    ocr_cers, ocr_wers, direct_cers, direct_wers = [], [], [], []
    field_correct = field_mismatched = field_missing = field_unexpected = 0
    needs_review = 0
    category_results = {}
    processing_methods = {}

    required = {
        "Invoice": {"invoice_number", "vendor_name", "invoice_date", "total_amount"},
        "Receipt": {"merchant_name", "transaction_date", "total_amount"},
        "General document": set(),
    }
    for filename in manifest:
        gt = json.loads((gt_dir / f"{Path(filename).stem}.json").read_text(encoding="utf-8"))
        path = dataset_dir / filename
        try:
            result = process_document(path)
            predicted = result["extracted_fields"]
            predicted_category = result["classification"]["document_type"]
            status = "success"
            error = None
            durations.append(result["metadata"]["overall_duration_seconds"])
            category = gt["document_type"]
            category_results.setdefault(category, {"count": 0, "success": 0, "failed": 0})
            category_results[category]["count"] += 1
            category_results[category]["success"] += 1
            for page in result["pages"]:
                method = page["processing_method"]
                processing_methods[method] = processing_methods.get(method, 0) + 1
            if result["validation"]["status"] == "needs_review":
                needs_review += 1
            page_conf = [p["ocr_confidence"] for p in result["pages"] if p["ocr_confidence"] is not None]
            confidences.extend(page_conf)
            actual_categories.append(gt["document_type"])
            predicted_categories.append(predicted_category)
            expected_fields = gt["expected_structured_fields"]
            if gt["document_type"] == "General document":
                field_result = {"accuracy": None, "correct": 0, "missing": 0,
                                "unexpected": 0, "mismatched": 0, "fields": {}}
            else:
                field_result = field_comparison(expected_fields, predicted, required[gt["document_type"]])
            field_correct += field_result.get("correct", 0)
            field_mismatched += field_result.get("mismatched", 0)
            field_missing += field_result.get("missing", 0)
            field_unexpected += field_result.get("unexpected", 0)

            if any(p["processing_method"] == "ocr" for p in result["pages"]):
                value_cer = cer(gt["expected_full_text"], result["combined_text"])
                value_wer = wer(gt["expected_full_text"], result["combined_text"])
                if value_cer is not None:
                    ocr_cers.append(value_cer)
                if value_wer is not None:
                    ocr_wers.append(value_wer)
            else:
                value_cer = cer(gt["expected_full_text"], result["combined_text"])
                value_wer = wer(gt["expected_full_text"], result["combined_text"])
                if value_cer is not None:
                    direct_cers.append(value_cer)
                if value_wer is not None:
                    direct_wers.append(value_wer)
        except Exception as exc:
            result = None
            predicted = {}
            predicted_category = "__failed__"
            status = "failed"
            error = str(exc)
            category_results.setdefault(gt["document_type"], {"count": 0, "success": 0, "failed": 0})
            category_results[gt["document_type"]]["count"] += 1
            category_results[gt["document_type"]]["failed"] += 1
            actual_categories.append(gt["document_type"])
            predicted_categories.append(predicted_category)
            field_result = {"accuracy": None, "error": error}

        document_results.append({
            "document": filename,
            "expected": gt,
            "predicted": predicted,
            "predicted_category": predicted_category,
            "status": status,
            "error": error,
            "field_comparison": field_result,
        })

    classification = classification_metrics(actual_categories, predicted_categories,
                                            ["Invoice", "Receipt", "General document"])
    mean_duration = sum(durations) / len(durations) if durations else None
    report = {
        "dataset_size": len(manifest),
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "evaluation_duration_seconds": time.perf_counter() - started,
        "pipeline_configuration": {"preprocessing": "grayscale, denoise, CLAHE; adaptive threshold disabled", "ocr": "Tesseract eng"},
        "aggregate_metrics": {
            "classification": classification,
            "mean_processing_duration_seconds": mean_duration,
            "median_processing_duration_seconds": statistics.median(durations) if durations else None,
            "mean_ocr_confidence": sum(confidences) / len(confidences) if confidences else None,
            "field_extraction_accuracy": (
                field_correct / (field_correct + field_mismatched + field_missing + field_unexpected)
                if field_correct + field_mismatched + field_missing + field_unexpected else None
            ),
            "field_extraction_counts": {
                "correct": field_correct,
                "mismatched": field_mismatched,
                "missing": field_missing,
                "unexpected": field_unexpected,
            },
            "review_rate": needs_review / len(manifest) if manifest else None,
            "category_breakdown": category_results,
            "processing_method_breakdown": processing_methods,
            "ocr_cer": sum(ocr_cers) / len(ocr_cers) if ocr_cers else None,
            "ocr_wer": sum(ocr_wers) / len(ocr_wers) if ocr_wers else None,
            "direct_text_cer": sum(direct_cers) / len(direct_cers) if direct_cers else None,
            "direct_text_wer": sum(direct_wers) / len(direct_wers) if direct_wers else None,
            "success_count": sum(r["status"] == "success" for r in document_results),
            "failure_count": sum(r["status"] == "failed" for r in document_results),
        },
        "documents": document_results,
        "preprocessing_benchmark": benchmark_scanned(dataset_dir, gt_dir),
        "limitations": ["Synthetic dataset", "Small controlled benchmark", "Not a production real-world performance guarantee"],
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["aggregate_metrics"], indent=2))
    print(f"Saved evaluation report to {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
