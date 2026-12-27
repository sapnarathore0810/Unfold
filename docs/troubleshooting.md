# Unfold Troubleshooting

## Python environment

Use Python 3.10 and activate `.venv`:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r backend\requirements.txt
```

If PowerShell blocks activation, inspect execution policy with `Get-ExecutionPolicy` and use your organization's approved policy or call `.venv\Scripts\python.exe` directly.

## Tesseract not recognized

Confirm Tesseract is installed and English data exists:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
```

The backend recognizes `tesseract` on `PATH` or the usual Program Files location. Restart the backend after changing `PATH`.

## CORS errors

The backend allows only local frontend origins `http://127.0.0.1:5173` and `http://localhost:5173`. Restart the backend after CORS configuration changes and use one of those exact origins.

## Port 8000 already in use

Find the listener:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

Stop only the identified Python process. Start the updated backend again from the project root.

## Backend offline

Verify health:

```powershell
curl.exe http://127.0.0.1:8000/api/v1/health
```

## OCR recognition errors

OCR depends on scan quality and text layout. Try a cleaner image and review raw OCR separately from normalized text. The pipeline may route low-text pages to OCR, but normalization cannot guarantee recognition.

## Invalid documents

Verify supported extensions and PDF/image signatures. Password-protected and corrupted PDFs are rejected.

## Missing evaluation report

Generate and run the benchmark:

```powershell
.\.venv\Scripts\python.exe evaluation\generate_dataset.py
.\.venv\Scripts\python.exe backend\evaluate.py
```

The API returns a not-run state until `evaluation/evaluation_report.json` exists.
