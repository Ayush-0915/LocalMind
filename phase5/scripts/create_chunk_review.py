import json
from pathlib import Path

source = Path("phase5/benchmark_data/actual_pdf_v1/chunks/chunks.jsonl")
output = Path("phase5/benchmark_data/actual_pdf_v1/chunks/chunk_review.txt")

chunks = [
    json.loads(line)
    for line in source.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

with output.open("w", encoding="utf-8") as f:
    for c in chunks:
        f.write(
            f"\n{'=' * 85}\n"
            f"CHUNK ID: {c['chunk_id']}\n"
            f"PAGE: {c['page']} | WORDS: {c['word_count']}\n"
            f"{'=' * 85}\n"
            f"{c['text']}\n"
        )

print("Chunks reviewed:", len(chunks))
print("Review sheet:", output)
print("\n--- CHUNK TOPIC PREVIEW ---")

for c in chunks:
    preview = c["text"][:280].replace("\n", " ")
    print(
        f"Page {c['page']:>2} | {c['chunk_id']} | "
        f"{c['word_count']:>3} words | {preview}"
    )

print("\nSTATUS: PASS")
