"""Generate 50 deterministic fictional documents for extended Unfold evaluation."""

import json
import random
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "extended_dataset"
GROUND_TRUTH = ROOT / "evaluation" / "extended_ground_truth"
SEED = 20261227


def font(size=24):
    candidates = [Path("C:/Windows/Fonts/arial.ttf"),
                  Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def invoice_text(index: int) -> str:
    vendors = ["Cedar Office Supplies", "Northstar Systems", "Bluebird Trading",
               "Atlas Components", "Greenfield Services"]
    currency = ["INR", "USD", "EUR", "GBP"][index % 4]
    quantity_one = 1 + index % 3
    unit_one = 100 + index * 10
    amount_one = quantity_one * unit_one
    quantity_two = 2 + index % 2
    unit_two = 50 + index * 5
    amount_two = quantity_two * unit_two
    subtotal = amount_one + amount_two
    tax = round(subtotal * 0.18, 2)
    displayed_total = subtotal + tax
    if index == 14:
        displayed_total += 1.0
    return "\n".join([
        "TAX INVOICE",
        f"Invoice Number: EXT-{100 + index}",
        f"Vendor: {vendors[index % len(vendors)]}",
        "Invoice Date: " + ("27/12/2026" if index % 2 == 0 else "2026-11-08"),
        "Due Date: " + ("10/01/2027" if index % 2 == 0 else "2026-12-08"),
        f"Currency: {currency}",
        "Description Quantity Unit Price Amount",
        f"Multi Word Product {quantity_one} {unit_one:.2f} {amount_one:.2f}",
        f"Service Item {quantity_two} {unit_two:.2f} {amount_two:.2f}",
        f"Subtotal: {currency} {subtotal:.2f}",
        f"Tax: {currency} {tax:.2f}",
        f"Total: {currency} {displayed_total:.2f}",
    ])


def expected_invoice_line_items(text: str) -> list[dict]:
    lines = text.splitlines()
    try:
        header = next(i for i, line in enumerate(lines)
                      if "Description Quantity Unit Price Amount" in line)
    except StopIteration:
        return []
    items = []
    for line in lines[header + 1:]:
        if line.startswith(("Subtotal:", "Tax:", "Total:")):
            break
        parts = line.rsplit(" ", 3)
        if len(parts) == 4:
            items.append({
                "description": parts[0],
                "quantity": parts[1],
                "unit_price": parts[2],
                "amount": parts[3],
            })
    return items


def receipt_text(index: int) -> str:
    return "\n".join([
        "RECEIPT",
        f"Merchant: Fictional Store {index}",
        f"Receipt Number: R-{500 + index}",
        "Transaction Date: " + ("12/01/2026" if index % 2 == 0 else "2026-02-14"),
        f"Subtotal: INR {300 + index}.00",
        f"Tax: INR {54 + index}.00",
        f"Total: INR {354 + index * 2}.00",
    ])


def general_text(index: int) -> str:
    return "\n".join([
        "General Document",
        f"Project memorandum {index}",
        "Operations reviewed the schedule and requested a status update.",
    ])


def mixed_text(index: int) -> str:
    return "\n".join([
        "TAX INVOICE",
        f"Invoice Number: MIX-{700 + index}",
        f"Vendor: Mixed Layout Company {index}",
        "Invoice Date: 05.03.2026",
        "Description Quantity Unit Price Amount",
        f"Part Assembly {index + 1} 125.00 125.00",
        "Subtotal: INR 125.00",
        "Tax: INR 22.50",
        "Total: INR 147.50",
    ])


def render_pdf(path: Path, text: str, multipage: bool = False):
    document = pymupdf.open()
    pages = [text]
    if multipage:
        pages.append("Continuation Sheet\nDescription Quantity Unit Price Amount\nAdd On Item 1 25.00 25.00")
    for page_text in pages:
        page = document.new_page(width=595, height=842)
        y = 55
        for line in page_text.split("\n"):
            if "Description Quantity Unit Price Amount" in line:
                for x, value in zip((55, 260, 355, 470),
                                    ("Description", "Quantity", "Unit Price", "Amount")):
                    page.insert_text((x, y), value, fontsize=9)
                y += 23
                continue
            if line.startswith(("Multi Word Product ", "Service Item ",
                                "Part Assembly ", "Add On Item ")):
                parts = line.rsplit(" ", 3)
                if len(parts) == 4:
                    for x, value in zip((55, 260, 355, 470), parts):
                        page.insert_text((x, y), value, fontsize=9)
                    y += 23
                    continue
            page.insert_text((55, y), line, fontsize=9)
            y += 23
    document.save(path)
    document.close()


def render_image(path: Path, text: str, condition: str, rng: np.random.Generator):
    image = Image.new("RGB", (1653, 2339), "white")
    draw = ImageDraw.Draw(image)
    y = 100
    for line in text.split("\n"):
        draw.text((120, y), line, fill=(20, 20, 20), font=font(38))
        y += 105
    array = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    if condition == "blur":
        array = cv2.GaussianBlur(array, (9, 9), 2)
    elif condition == "noise":
        array = np.clip(array + rng.normal(0, 18, array.shape), 0, 255).astype(np.uint8)
    elif condition == "low_contrast":
        array = cv2.convertScaleAbs(array, alpha=0.45, beta=115)
    elif condition == "rotated":
        height, width = array.shape[:2]
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), 3.0, 1.0)
        array = cv2.warpAffine(array, matrix, (width, height), borderValue=(255, 255, 255))
    cv2.imwrite(str(path), array)


def fields(category: str, text: str) -> dict:
    if category == "General document":
        return {"full_text": text}
    if category == "Invoice":
        lines = text.splitlines()
        def find(prefix):
            for line in lines:
                if line.startswith(prefix):
                    return line[len(prefix):].strip()
            return None
        return {
            "invoice_number": find("Invoice Number:"),
            "vendor_name": find("Vendor:"),
            "invoice_date": find("Invoice Date:"),
            "due_date": find("Due Date:"),
            "currency": find("Currency:"),
            "subtotal": find("Subtotal:").split()[-1] if find("Subtotal:") else None,
            "tax_amount": find("Tax:").split()[-1] if find("Tax:") else None,
            "total_amount": find("Total:").split()[-1] if find("Total:") else None,
        }
    if category == "Receipt":
        lines = text.splitlines()
        def find(prefix):
            for line in lines:
                if line.startswith(prefix):
                    return line[len(prefix):].strip()
            return None
        return {
            "merchant_name": find("Merchant:"),
            "receipt_number": find("Receipt Number:"),
            "transaction_date": find("Transaction Date:"),
            "subtotal": find("Subtotal:").split()[-1] if find("Subtotal:") else None,
            "tax_amount": find("Tax:").split()[-1] if find("Tax:") else None,
            "total_amount": find("Total:").split()[-1] if find("Total:") else None,
        }
    return {}


def main():
    random.seed(SEED)
    rng = np.random.default_rng(SEED)
    DATASET.mkdir(parents=True, exist_ok=True)
    GROUND_TRUTH.mkdir(parents=True, exist_ok=True)
    manifest = []
    specs = []
    conditions = ["clean", "blur", "noise", "low_contrast", "rotated"]
    for i in range(15):
        specs.append((f"extended_digital_invoice_{i+1:02}.pdf", "Invoice", "pdf", "digital", invoice_text(i), "digital_pdf"))
    for i in range(15):
        specs.append((f"extended_scanned_invoice_{i+1:02}.png", "Invoice", "png", "ocr", invoice_text(i),
                      conditions[i % len(conditions)]))
    for i in range(10):
        extension = "pdf" if i < 5 else "png"
        specs.append((f"extended_receipt_{i+1:02}.{extension}", "Receipt", extension,
                      "digital" if i < 5 else "ocr", receipt_text(i),
                      "digital_pdf" if i < 5 else conditions[i % len(conditions)]))
    for i in range(5):
        extension = "pdf" if i < 3 else "png"
        specs.append((f"extended_general_{i+1:02}.{extension}", "General document", extension,
                      "digital" if i < 3 else "ocr", general_text(i),
                      "digital_pdf" if i < 3 else conditions[i % len(conditions)]))
    for i in range(5):
        specs.append((f"extended_mixed_{i+1:02}.pdf", "Invoice", "pdf", "multipage",
                      mixed_text(i), "mixed_multipage"))

    for filename, category, extension, processing_category, text, condition in specs:
        path = DATASET / filename
        if extension == "pdf":
            render_pdf(path, text, processing_category == "multipage")
        else:
            render_image(path, text, condition, rng)
        expected_full_text = text
        if processing_category == "multipage":
            expected_full_text += "\nContinuation Sheet\nDescription Quantity Unit Price Amount\nAdd On Item 1 25.00 25.00"
        gt = {
            "document_id": path.stem,
            "filename": filename,
            "document_type": category,
            "document_format": extension,
            "processing_category": processing_category,
            "condition": condition,
            "expected_full_text": expected_full_text,
            "expected_structured_fields": fields(category, text),
            "expected_line_items": expected_invoice_line_items(text) if category == "Invoice" else [],
            "expected_validation": {
                "applicable": category == "Invoice",
                "financial_valid": not ("EXT-114" in text),
            },
        }
        (GROUND_TRUTH / f"{path.stem}.json").write_text(
            json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append(filename)
    (GROUND_TRUTH / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(manifest)} extended synthetic documents.")


if __name__ == "__main__":
    main()
