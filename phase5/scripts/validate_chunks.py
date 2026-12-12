import json
from pathlib import Path
from collections import defaultdict

path = Path("phase5/benchmark_data/actual_pdf_v1/chunks/chunks.jsonl")

chunks = []
with path.open("r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            chunks.append(json.loads(line))

ids = [c["chunk_id"] for c in chunks]
by_page = defaultdict(list)

for c in chunks:
    by_page[(c["document"], c["page"])].append(c)

print("Total chunks:", len(chunks))
print("Unique IDs:", len(set(ids)))
print("Unique source pages:", len(by_page))
print("Empty chunks:", sum(not c["text"].strip() for c in chunks))
print("Chunks over 250 words:", sum(c["word_count"] > 250 for c in chunks))
print("Invalid extraction methods:", sum(
    c["extraction_method"] != "native_text" for c in chunks
))

print("\nSample chunks:")
for c in chunks[:3]:
    print(
        f"ID={c['chunk_id']} | Page={c['page']} | "
        f"Index={c['chunk_index']} | Words={c['word_count']}"
    )
    print(c["text"][:180].replace("\n", " "), "\n")

print("Validation:")
assert len(chunks) == 26
assert len(ids) == len(set(ids)), "Duplicate chunk IDs"
assert all(c["text"].strip() for c in chunks), "Empty chunk"
assert all(c["word_count"] <= 250 for c in chunks), "Chunk too large"
assert all(c["extraction_method"] == "native_text" for c in chunks)
assert all(c["word_count"] == len(c["text"].split()) for c in chunks)
assert all(c["document"] and isinstance(c["page"], int) for c in chunks)

for page_chunks in by_page.values():
    page_chunks.sort(key=lambda c: c["chunk_index"])
    for previous, current in zip(page_chunks, page_chunks[1:]):
        assert current["chunk_index"] == previous["chunk_index"] + 1
        assert current["start_word"] == previous["end_word"] - 50, (
            "Unexpected overlap between chunks"
        )

print("STATUS: PASS")
