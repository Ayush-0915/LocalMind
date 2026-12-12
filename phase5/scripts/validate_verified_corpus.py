import json
from pathlib import Path

path = Path("phase5/benchmark_data/actual_pdf_v1/verified_text/native_pages.jsonl")

records = []
with path.open("r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            records.append(json.loads(line))

pages = [r.get("page") for r in records]
methods = [r.get("extraction_method") for r in records]

print("Records:", len(records))
print("Unique pages:", len(set(pages)))
print("Methods:", sorted(set(methods)))
print("Total words:", sum(len(r.get("text", "").split()) for r in records))

print("\nFirst record:")
print(json.dumps(records[0], ensure_ascii=False, indent=2)[:1200])

print("\nValidation:")
assert len(records) == 14, "Expected 14 native-text pages"
assert len(set(pages)) == 14, "Duplicate or missing page numbers"
assert all(isinstance(p, int) for p in pages), "Invalid page number"
assert all(r.get("text", "").strip() for r in records), "Empty page text found"
assert all(m == "native_text" for m in methods), "Non-native page found"
assert len(set(r.get("document") for r in records)) == 1, "Unexpected document count"

print("STATUS: PASS")
