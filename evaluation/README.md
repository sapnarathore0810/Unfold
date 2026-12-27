# Synthetic Unfold Evaluation

This directory contains a fixed, synthetic labelled benchmark. It is not evidence of production-grade real-world performance.

## Generate

```powershell
.\.venv\Scripts\python.exe evaluation/generate_dataset.py
```

This creates 12 fictional documents and independent JSON ground truth under `evaluation/dataset/` and `evaluation/ground_truth/`.

## Run

```powershell
.\.venv\Scripts\python.exe backend/evaluate.py
```

The report is written to `evaluation/evaluation_report.json`. It does not use SQLite operational history or modify uploads/review records.

## Metrics

- CER/WER use character/word edit distance.
- Field extraction accuracy compares automatic predictions to labelled fields with documented date and numeric normalization.
- Classification metrics include per-category precision, recall, F1 and macro F1.
- OCR confidence is reported separately and is not extraction accuracy.
- Lower CER/WER are better.

The preprocessing comparison uses original, grayscale, existing normal preprocessing and adaptive thresholding on the same small scanned subset. It does not automatically change production preprocessing.

## Extended 50-document benchmark

Generate and run:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_extended_dataset.py
.\.venv\Scripts\python.exe backend/evaluate_extended.py
```

The separate report is `evaluation/evaluation_extended_report.json`. It contains 15 digital PDF invoices, 15 scanned invoices, 10 receipts, 5 general documents and 5 multipage/mixed documents. The original 12-document report remains unchanged.
