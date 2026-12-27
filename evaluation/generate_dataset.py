"""Generate a fixed synthetic labelled dataset for local Unfold evaluation."""

import json
import random
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "dataset"
GROUND_TRUTH = ROOT / "evaluation" / "ground_truth"
SEED = 20261227


DOCUMENTS = [
    ("digital_invoice_01.pdf", "Invoice", "pdf", "digital", "INV-100\nVendor: ACME Services\nInvoice Date: 27/12/2026\nSubtotal: INR 1,000.00\nTax: INR 180.00\nTotal: INR 1,180.00"),
    ("digital_invoice_02.pdf", "Invoice", "pdf", "digital", "Tax Invoice\nInvoice Number: INV-204\nSeller: North Star LLP\nInvoice Date: 2026-11-08\nSubtotal: USD 2,500.00\nTax: USD 250.00\nGrand Total: USD 2,750.00"),
    ("digital_invoice_03.pdf", "Invoice", "pdf", "digital", "Invoice\nInvoice Number: INV-300\nVendor: Beta Traders\nDate: 05.03.2026\nSub Total: GBP 750.10\nVAT: GBP 150.02\nAmount Payable: GBP 900.12"),
    ("scanned_invoice_01.png", "Invoice", "png", "ocr", "TAX INVOICE\nInvoice Number: INV-100\nVendor: ACME Services\nInvoice Date: 27/12/2026\nSubtotal: INR 1,000.00\nTax: INR 180.00\nTotal: INR 1,180.00"),
    ("scanned_invoice_02.png", "Invoice", "png", "ocr", "Invoice\nInvoice Number: INV-410\nVendor: Delta Works\nInvoice Date: 14-06-2026\nSubtotal: EUR 1,25,000.50\nTax: EUR 12,500.05\nInvoice Total: EUR 137500.55"),
    ("digital_receipt_01.pdf", "Receipt", "pdf", "digital", "Receipt\nMerchant: Corner Cafe\nReceipt Number: R-77\nTransaction Date: 12/01/2026\nSubtotal: USD 18.50\nTax: USD 1.48\nTotal: USD 19.98"),
    ("digital_receipt_02.pdf", "Receipt", "pdf", "digital", "Merchant: Metro Store\nReceipt\nReceipt Number: R-88\nDate: 2026-02-14\nSubtotal: INR 300.00\nGST: INR 54.00\nAmount Paid: INR 354.00"),
    ("scanned_receipt_01.png", "Receipt", "png", "ocr", "RECEIPT\nMerchant: Green Market\nReceipt Number: R-91\nTransaction Date: 09/05/2026\nSubtotal: INR 500.00\nTax: INR 90.00\nTotal: INR 590.00"),
    ("general_01.pdf", "General document", "pdf", "digital", "Project Meeting Notes\nParticipants discussed the launch timeline and assigned action items for the operations team."),
    ("general_02.png", "General document", "png", "ocr", "Internal Memorandum\nOperations reviewed the current schedule and requested a status update from the project team."),
    ("multipage_invoice.pdf", "Invoice", "pdf", "multipage", "Invoice Number: MP-12\nVendor: MultiPage Co\nInvoice Date: 01/04/2026\nSubtotal: INR 2,000.00\nTax: INR 360.00\nTotal: INR 2,360.00"),
    ("invalid_invoice.pdf", "Invoice", "pdf", "digital", "TAX INVOICE\nInvoice Number: BAD-1\nVendor: Inconsistent Ltd\nInvoice Date: 30/04/2026\nSubtotal: INR 100.00\nTax: INR 18.00\nTotal: INR 130.00"),
]


def font(size=30):
    candidates = [Path("C:/Windows/Fonts/arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def render_image(path: Path, text: str, variation: str = ""):
    image = Image.new("RGB", (1400, 900), "white")
    draw = ImageDraw.Draw(image)
    y = 80
    for line in text.split("\n"):
        draw.text((90, y), line, fill=(20, 20, 20), font=font(34))
        y += 82
    array = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    if variation == "blur":
        array = cv2.GaussianBlur(array, (7, 7), 1.2)
    elif variation == "noise":
        rng = np.random.default_rng(SEED)
        array = np.clip(array + rng.normal(0, 12, array.shape), 0, 255).astype(np.uint8)
    elif variation == "low_contrast":
        array = cv2.convertScaleAbs(array, alpha=0.55, beta=90)
    cv2.imwrite(str(path), array)


def save_pdf(path: Path, text: str, multipage: bool = False):
    document = pymupdf.open()
    pages = [text, "Continuation: payment terms net thirty days."]
    for page_text in (pages if multipage else [text]):
        page = document.new_page(width=595, height=842)
        page.insert_text((72, 72), page_text, fontsize=11)
    document.save(path)
    document.close()


def fields_for(category: str, text: str) -> dict:
    import re
    if category == "General document":
        return {"full_text": text}
    if category == "Invoice":
        number = re.search(r"(?:Invoice Number:\s*|Invoice\s*$)([A-Z]+-\d+)", text, re.M)
        vendor = re.search(r"(?:Vendor|Seller):\s*(.+)", text)
        date = re.search(r"(?:Invoice Date|Date):\s*(.+)", text)
        subtotal = re.search(r"(?:Subtotal|Sub Total):\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
        tax = re.search(r"(?:Tax|VAT):\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
        total = re.search(r"(?:Total|Grand Total|Amount Payable|Invoice Total):\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
        return {
            "invoice_number": number.group(1) if number else None,
            "vendor_name": vendor.group(1) if vendor else None,
            "invoice_date": date.group(1) if date else None,
            "subtotal": subtotal.group(1).replace(",", "") if subtotal else None,
            "tax_amount": tax.group(1).replace(",", "") if tax else None,
            "total_amount": total.group(1).replace(",", "") if total else None,
        }
    merchant = re.search(r"Merchant:\s*(.+)", text)
    number = re.search(r"Receipt Number:\s*(.+)", text)
    date = re.search(r"(?:Transaction Date|Date):\s*(.+)", text)
    subtotal = re.search(r"Subtotal:\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
    tax = re.search(r"(?:Tax|GST):\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
    total = re.search(r"(?:Total|Amount Paid):\s*(?:[A-Z]{3}\s*)?([0-9,]+(?:\.[0-9]+)?)", text)
    return {
        "merchant_name": merchant.group(1) if merchant else None,
        "receipt_number": number.group(1) if number else None,
        "transaction_date": date.group(1) if date else None,
        "subtotal": subtotal.group(1).replace(",", "") if subtotal else None,
        "tax_amount": tax.group(1).replace(",", "") if tax else None,
        "total_amount": total.group(1).replace(",", "") if total else None,
    }


def main():
    random.seed(SEED)
    DATASET.mkdir(parents=True, exist_ok=True)
    GROUND_TRUTH.mkdir(parents=True, exist_ok=True)
    manifest = []
    variations = ["", "blur", "noise", "low_contrast"]
    for index, (filename, category, extension, processing_category, text) in enumerate(DOCUMENTS):
        path = DATASET / filename
        if extension == "pdf":
            save_pdf(path, text, processing_category == "multipage")
        else:
            render_image(path, text, variations[index % len(variations)])
        gt = {
            "document_id": path.stem,
            "filename": filename,
            "document_type": category,
            "document_format": extension,
            "processing_category": processing_category,
            "expected_full_text": text,
            "expected_structured_fields": fields_for(category, text),
            "expected_validation": {"applicable": True},
        }
        ground_truth_path = GROUND_TRUTH / f"{path.stem}.json"
        ground_truth_path.write_text(json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append(filename)
    (GROUND_TRUTH / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(manifest)} synthetic documents.")


if __name__ == "__main__":
    main()
