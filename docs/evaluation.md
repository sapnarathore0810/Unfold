# Unfold Synthetic Evaluation

## Dataset

The reproducible synthetic dataset contains 12 documents: 7 invoices, 3 receipts and 2 general documents. It includes digital PDFs, images, one multipage PDF, date and currency variations, optional missing fields and one inconsistent invoice total.

Ground truth is authored independently of pipeline predictions and stored in `evaluation/ground_truth/`. Synthetic data must not be presented as real-world or private-document performance.

## Metrics

- **CER:** character edit distance divided by reference character count.
- **WER:** word edit distance divided by reference word count.
- **Field extraction accuracy:** correct field predictions divided by correct + mismatched + missing + unexpected populated-field outcomes in the report denominator.
- **Classification accuracy:** correctly classified documents divided by documents.
- **Precision, recall and F1:** calculated per category; macro F1 is the unweighted category mean.
- **OCR confidence:** reported separately and excluded as an accuracy metric.

Empty text references and zero denominators are reported rather than silently converted to perfect values.

## Latest verified report

The saved report is `evaluation/evaluation_report.json`.

- Dataset: 12 documents.
- Classification accuracy: 100%.
- Macro F1: 1.0.
- Field extraction accuracy: 82.86%.
- OCR CER: 0.100514.
- OCR WER: 0.091667.
- Direct-text CER: 0.007804.
- Direct-text WER: 0.0.
- Mean OCR confidence: 95.38%.
- Success/failure: 12/0.
- Processing method breakdown: 8 direct-text pages and 5 OCR pages.

The preprocessing subset compared original, grayscale, existing preprocessing and adaptive thresholding on the same small image subset. The tested values did not differ in CER/WER.

## Procedure

```powershell
.\.venv\Scripts\python.exe evaluation\generate_dataset.py
.\.venv\Scripts\python.exe backend\evaluate.py
```

The report is separate from operational SQLite history and does not modify approved records or uploads.
