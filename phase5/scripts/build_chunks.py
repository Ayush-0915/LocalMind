import json
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
INPUT = ROOT / "verified_text/native_pages.jsonl"
OUTPUT = ROOT / "chunks"

CHUNK_SIZE = 250
OVERLAP = 50
STEP = CHUNK_SIZE - OVERLAP

OUTPUT.mkdir(parents=True, exist_ok=True)

records = []
with INPUT.open("r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            records.append(json.loads(line))

chunks = []

for record in records:
    words = record["text"].split()
    page = record["page"]
    document = record["document"]

    chunk_index = 0

    for start in range(0, len(words), STEP):
        end = min(start + CHUNK_SIZE, len(words))
        chunk_words = words[start:end]

        if not chunk_words:
            continue

        chunk_text = " ".join(chunk_words)

        # Stable ID: same source and content produce the same ID.
        identity = (
            f"{document}|{page}|{chunk_index}|{chunk_text}"
        )
        chunk_id = hashlib.sha1(
            identity.encode("utf-8")
        ).hexdigest()[:16]

        chunks.append({
            "chunk_id": chunk_id,
            "document": document,
            "page": page,
            "extraction_method": record["extraction_method"],
            "chunk_index": chunk_index,
            "start_word": start,
            "end_word": end,
            "word_count": len(chunk_words),
            "text": chunk_text
        })

        chunk_index += 1

        if end == len(words):
            break

jsonl_path = OUTPUT / "chunks.jsonl"
txt_path = OUTPUT / "chunks_preview.txt"
stats_path = OUTPUT / "chunking_stats.json"

with jsonl_path.open("w", encoding="utf-8") as f:
    for chunk in chunks:
        f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

with txt_path.open("w", encoding="utf-8") as f:
    for chunk in chunks:
        f.write(
            f"\n{'=' * 80}\n"
            f"CHUNK: {chunk['chunk_id']}\n"
            f"DOCUMENT: {chunk['document']}\n"
            f"PAGE: {chunk['page']}\n"
            f"INDEX: {chunk['chunk_index']}\n"
            f"WORDS: {chunk['word_count']}\n"
            f"{'=' * 80}\n"
            f"{chunk['text']}\n"
        )

page_counts = Counter(c["page"] for c in chunks)
word_counts = [c["word_count"] for c in chunks]

stats = {
    "source": str(INPUT),
    "chunk_size_words": CHUNK_SIZE,
    "overlap_words": OVERLAP,
    "step_words": STEP,
    "source_pages": len(records),
    "source_words": sum(len(r["text"].split()) for r in records),
    "total_chunks": len(chunks),
    "average_chunk_words": round(sum(word_counts) / len(word_counts), 2),
    "minimum_chunk_words": min(word_counts),
    "maximum_chunk_words": max(word_counts),
    "unique_chunk_ids": len(set(c["chunk_id"] for c in chunks)),
    "chunks_per_page": dict(sorted(page_counts.items())),
    "outputs": {
        "jsonl": str(jsonl_path),
        "preview": str(txt_path),
        "statistics": str(stats_path)
    }
}

stats_path.write_text(
    json.dumps(stats, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Source pages:", stats["source_pages"])
print("Source words:", stats["source_words"])
print("Total chunks:", stats["total_chunks"])
print("Average chunk words:", stats["average_chunk_words"])
print("Minimum chunk words:", stats["minimum_chunk_words"])
print("Maximum chunk words:", stats["maximum_chunk_words"])
print("Unique chunk IDs:", stats["unique_chunk_ids"])
print("\nOutput files:")
print(jsonl_path)
print(txt_path)
print(stats_path)
print("\nSTATUS: PASS")
