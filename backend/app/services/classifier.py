"""Explainable rule-based document classification."""

import re
from typing import Any


CLASSIFICATION_RULES = {
    "Invoice": [
        ("invoice", 3), ("tax invoice", 5), ("invoice number", 4),
        ("bill to", 2), ("due date", 2), ("subtotal", 3), ("gst", 2),
    ],
    "Receipt": [
        ("receipt", 5), ("merchant", 3), ("thank you", 2), ("change", 2),
        ("cashier", 3), ("transaction", 2), ("paid", 1),
    ],
}


def classify_document(text: str) -> dict[str, Any]:
    normalized = re.sub(r"\s+", " ", text or "").lower()
    scores: dict[str, float] = {}
    evidence: dict[str, list[str]] = {}
    explanations: dict[str, str] = {}

    for document_type, rules in CLASSIFICATION_RULES.items():
        matches: list[str] = []
        score = 0.0
        for term, weight in rules:
            if term in normalized:
                matches.append(term)
                score += weight
        scores[document_type] = score
        evidence[document_type] = matches
        explanations[document_type] = (
            f"Matched {len(matches)} relevant term(s): {', '.join(matches)}."
            if matches else "No relevant terminology was found."
        )

    ranked = sorted(scores, key=lambda name: scores[name], reverse=True)
    best = ranked[0]
    if scores[best] < 3:
        return {
            "document_type": "General document",
            "score": 0.0,
            "matching_evidence": [],
            "explanation": "Insufficient classification evidence; defaulted to General document.",
        }
    if scores["Invoice"] == scores["Receipt"]:
        return {
            "document_type": "General document",
            "score": scores[best],
            "matching_evidence": evidence[best],
            "explanation": "Classification signals were tied; defaulted to General document.",
        }
    return {
        "document_type": best,
        "score": scores[best],
        "matching_evidence": evidence[best],
        "explanation": explanations[best] + " Heuristic score is not a calibrated probability.",
    }
