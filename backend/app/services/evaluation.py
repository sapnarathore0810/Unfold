"""Standard-library metrics for the synthetic Unfold evaluation."""

from collections import Counter
from decimal import Decimal, InvalidOperation
from datetime import datetime
from typing import Iterable


def edit_distance(reference: list[str] | str, hypothesis: list[str] | str) -> int:
    ref = list(reference) if isinstance(reference, str) else reference
    hyp = list(hypothesis) if isinstance(hypothesis, str) else hypothesis
    previous = list(range(len(hyp) + 1))
    for i, ref_value in enumerate(ref, 1):
        current = [i]
        for j, hyp_value in enumerate(hyp, 1):
            current.append(min(current[-1] + 1, previous[j] + 1,
                               previous[j - 1] + (ref_value != hyp_value)))
        previous = current
    return previous[-1]


def cer(reference: str, hypothesis: str) -> float | None:
    if not reference:
        return None if hypothesis else 0.0
    return edit_distance(reference, hypothesis) / len(reference)


def wer(reference: str, hypothesis: str) -> float | None:
    ref_words = reference.split()
    if not ref_words:
        return None if hypothesis.split() else 0.0
    return edit_distance(ref_words, hypothesis.split()) / len(ref_words)


def normalize_number(value) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", "").replace("₹", "").replace("Rs.", "").strip())
    except (InvalidOperation, ValueError):
        return None


def normalize_date(value):
    if value in (None, ""):
        return None
    value = str(value).strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return value


def field_comparison(expected: dict, predicted: dict, required: Iterable[str]) -> dict:
    required = set(required)
    correct = missing = unexpected = mismatched = 0
    fields = {}
    for key in sorted(set(expected) | set(predicted)):
        if key in {"source_method"}:
            continue
        exp = expected.get(key)
        pred = predicted.get(key)
        if exp in (None, "") and pred in (None, ""):
            continue
        if exp in (None, ""):
            unexpected += 1
            status = "unexpected"
        elif pred in (None, ""):
            missing += 1
            status = "missing"
        elif key in {"invoice_date", "due_date", "transaction_date"}:
            match = normalize_date(exp) == normalize_date(pred)
            if match:
                correct += 1
            else:
                mismatched += 1
            status = "match" if match else "mismatch"
        elif normalize_number(exp) is not None or normalize_number(pred) is not None:
            match = normalize_number(exp) == normalize_number(pred)
            if match:
                correct += 1
            else:
                mismatched += 1
            status = "match" if match else "mismatch"
        else:
            match = str(exp).strip() == str(pred).strip()
            if match:
                correct += 1
            else:
                mismatched += 1
            status = "match" if match else "mismatch"
        fields[key] = {"expected": exp, "predicted": pred, "status": status}
    denominator = correct + mismatched + missing + unexpected
    return {
        "accuracy": correct / denominator if denominator else None,
        "correct": correct,
        "missing": missing,
        "unexpected": unexpected,
        "mismatched": mismatched,
        "fields": fields,
    }


def classification_metrics(actual: list[str], predicted: list[str], categories: list[str]) -> dict:
    labels = Counter(actual)
    matrix_columns = categories + ["__failed__"]
    matrix = {ref: {pred: 0 for pred in matrix_columns} for ref in categories}
    for ref, pred in zip(actual, predicted):
        if pred not in categories:
            pred = "__failed__"
        if ref in matrix:
            matrix[ref][pred] = matrix[ref].get(pred, 0) + 1
    per_category = {}
    f1s = []
    for category in categories:
        tp = sum(1 for ref, pred in zip(actual, predicted)
                 if ref == category and pred == category)
        fp = sum(1 for ref, pred in zip(actual, predicted)
                 if ref != category and pred == category)
        fn = sum(1 for ref, pred in zip(actual, predicted)
                 if ref == category and pred != category)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_category[category] = {"precision": precision, "recall": recall, "f1": f1}
        f1s.append(f1)
    correct = sum(ref == pred for ref, pred in zip(actual, predicted))
    return {
        "accuracy": correct / len(actual) if actual else None,
        "macro_f1": (sum(f1s) / len(f1s) if f1s and actual else None),
        "per_category": per_category,
        "confusion_matrix": matrix,
    }
