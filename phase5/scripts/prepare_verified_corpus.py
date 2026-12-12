from pathlib import Path
import re
import json

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
SOURCE = ROOT / "extracted_text/ESI_Unit-3_4_Notes.txt"
OUTPUT = ROOT / "verified_text"

OUTPUT.mkdir(parents=True, exist_ok=True)

content = SOURCE.read_text(encoding="utf-8")

pattern = re.compile(
    r"=+\s*\nDOCUMENT: (.*?)\nPAGE: (\d+)\nMETHOD: (.*?)\n=+\s*\n(.*?)(?=\n=+\s*\nDOCUMENT:|\Z)",
    re.DOTALL
)

pages = []

for match in pattern.finditer(content):
    filename, page_number, method, text = match.groups()

    if method.strip() != "native_text":
        continue

    text = text.strip()

    if len(text) < 50:
        continue

    pages.append({
        "document": filename.strip(),
        "page": int(page_number),
        "extraction_method": method.strip(),
        "text": text,
        "review_status": "native_extraction_pending_content_review"
    })

jsonl_path = OUTPUT / "native_pages.jsonl"
txt_path = OUTPUT / "native_pages.txt"

with jsonl_path.open("w", encoding="utf-8") as f:
    for page in pages:
        f.write(json.dumps(page, ensure_ascii=False) + "\n")

with txt_path.open("w", encoding="utf-8") as f:
    for page in pages:
        f.write(
            f"\n--- SOURCE: {page['document']} | PAGE: {page['page']} ---\n"
            f"{page['text']}\n"
        )

print("Native pages:", len(pages))
print("OCR pages excluded:", 15 - len(pages))
print("Total words:", sum(len(p["text"].split()) for p in pages))
print("JSONL:", jsonl_path)
print("Text:", txt_path)
print("STATUS: PASS" if pages else "STATUS: FAIL")
