from pathlib import Path
from statistics import mean
import json
import re
import pymupdf
import pytesseract
from PIL import Image
from pytesseract import Output

# ---------------- CONFIGURATION ----------------

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
PDF_DIR = ROOT / "raw_pdfs"
TEXT_DIR = ROOT / "extracted_text"

TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
OCR_DPI = 300
OCR_PSM = 11
NATIVE_TEXT_MIN_CHARS = 40

pytesseract.pytesseract.tesseract_cmd = TESSERACT

TEXT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------- HELPERS ----------------

def safe_name(filename):
    name = Path(filename).stem
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", name)
    return name.strip("_")

def run_ocr(page):
    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(OCR_DPI / 72, OCR_DPI / 72),
        alpha=False
    )

    image = Image.frombytes(
        "RGB",
        [pix.width, pix.height],
        pix.samples
    )

    data = pytesseract.image_to_data(
        image,
        lang="eng",
        config=f"--oem 3 --psm {OCR_PSM}",
        output_type=Output.DICT
    )

    words = []
    confidences = []

    for word, conf in zip(data["text"], data["conf"]):
        word = word.strip()

        try:
            score = float(conf)
        except (ValueError, TypeError):
            continue

        if word and score >= 0:
            words.append(word)
            confidences.append(score)

    text = " ".join(words)
    confidence = mean(confidences) if confidences else None

    return text, confidence, len(words)

# ---------------- MAIN EXTRACTION ----------------

if not PDF_DIR.exists():
    raise FileNotFoundError(f"PDF directory not found: {PDF_DIR}")

pdf_files = sorted(PDF_DIR.glob("*.pdf"))

if not pdf_files:
    raise FileNotFoundError("No PDF files found.")

manifest = {
    "benchmark_version": "actual_pdf_v1",
    "ocr_engine": "Tesseract",
    "ocr_version": str(pytesseract.get_tesseract_version()),
    "ocr_dpi": OCR_DPI,
    "ocr_psm": OCR_PSM,
    "documents": []
}

quality = []

print("=" * 65)
print("LOCALMIND - PDF CORPUS EXTRACTION")
print("=" * 65)

for pdf_path in pdf_files:

    print(f"\nProcessing: {pdf_path.name}")

    doc = pymupdf.open(pdf_path)

    document_id = safe_name(pdf_path.name)
    output_path = TEXT_DIR / f"{document_id}.txt"

    page_records = []
    document_parts = []

    native_pages = 0
    ocr_pages = 0
    total_words = 0

    for page_index, page in enumerate(doc):

        page_number = page_index + 1
        native_text = page.get_text("text").strip()

        if len(native_text) >= NATIVE_TEXT_MIN_CHARS:

            extracted_text = native_text
            method = "native_text"
            confidence = None
            word_count = len(native_text.split())
            native_pages += 1

        else:

            extracted_text, confidence, word_count = run_ocr(page)
            method = "tesseract_ocr"
            ocr_pages += 1

        total_words += word_count

        document_parts.append(
            f"\n{'=' * 25}\n"
            f"DOCUMENT: {pdf_path.name}\n"
            f"PAGE: {page_number}\n"
            f"METHOD: {method}\n"
            f"{'=' * 25}\n\n"
            f"{extracted_text}\n"
        )

        record = {
            "page": page_number,
            "method": method,
            "character_count": len(extracted_text),
            "word_count": word_count,
            "ocr_confidence": (
                round(confidence, 2)
                if confidence is not None else None
            ),
            "review_status": (
                "manual_review_required"
                if method == "tesseract_ocr"
                else "native_extraction"
            )
        }

        page_records.append(record)

        quality.append({
            "document": pdf_path.name,
            **record
        })

        print(
            f"  Page {page_number:02d}/{len(doc):02d} | "
            f"{method} | "
            f"words={word_count} | "
            f"confidence={confidence if confidence is not None else 'N/A'}"
        )

    output_path.write_text(
        "".join(document_parts),
        encoding="utf-8"
    )

    document_record = {
        "document_id": document_id,
        "filename": pdf_path.name,
        "file_size_bytes": pdf_path.stat().st_size,
        "page_count": len(doc),
        "native_text_pages": native_pages,
        "ocr_pages": ocr_pages,
        "total_words": total_words,
        "extracted_text_file": str(output_path).replace("\\", "/"),
        "pages": page_records
    }

    manifest["documents"].append(document_record)

    print(f"  Saved: {output_path}")

    doc.close()

# ---------------- SAVE REPORTS ----------------

manifest_path = ROOT / "manifest.json"
quality_path = ROOT / "extraction_quality.json"
review_path = ROOT / "extraction_review.json"

manifest_path.write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

quality_path.write_text(
    json.dumps(quality, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

review_items = [
    item for item in quality
    if item["method"] == "tesseract_ocr"
]

review_path.write_text(
    json.dumps(review_items, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print("EXTRACTION SUMMARY")
print("=" * 65)

print("Documents:", len(manifest["documents"]))
print("Total pages:", sum(d["page_count"] for d in manifest["documents"]))
print("Native text pages:", sum(d["native_text_pages"] for d in manifest["documents"]))
print("OCR pages:", sum(d["ocr_pages"] for d in manifest["documents"]))
print("Total extracted words:", sum(d["total_words"] for d in manifest["documents"]))
print("Pages requiring manual review:", len(review_items))

print("\nGenerated files:")
print(manifest_path)
print(quality_path)
print(review_path)

print("\nSTATUS: EXTRACTION COMPLETE - VALIDATION PENDING")
