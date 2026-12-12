import json
import math
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
CHUNK_FILE = ROOT / "chunks/chunks.jsonl"
EMBEDDING_ROOT = ROOT / "embeddings"

MODELS = {
    "bge-m3": 1024,
    "qwen3-embedding-0.6b": 1024,
    "nomic-embed-text-v2-moe": 768,
    "embeddinggemma": 768
}

chunks = [
    json.loads(line)
    for line in CHUNK_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip()
]
expected_ids = {c["chunk_id"] for c in chunks}

print("Source chunks:", len(chunks))

for model, expected_dimensions in MODELS.items():
    path = EMBEDDING_ROOT / model / "embeddings.jsonl"

    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    ids = [r["chunk_id"] for r in records]
    actual_ids = set(ids)

    dimensions_ok = all(
        len(r["embedding"]) == expected_dimensions
        and r["dimensions"] == expected_dimensions
        for r in records
    )

    finite_ok = all(
        math.isfinite(float(v))
        for r in records
        for v in r["embedding"]
    )

    norms = [
        math.sqrt(sum(float(v) ** 2 for v in r["embedding"]))
        for r in records
    ]

    norms_ok = all(abs(n - 1.0) < 0.001 for n in norms)

    metadata_ok = all(
        r["document"] and
        isinstance(r["page"], int) and
        r["extraction_method"] == "native_text"
        for r in records
    )

    print("\nMODEL:", model)
    print("Vectors:", len(records))
    print("Unique IDs:", len(actual_ids))
    print("Missing IDs:", len(expected_ids - actual_ids))
    print("Unexpected IDs:", len(actual_ids - expected_ids))
    print("Dimensions valid:", dimensions_ok)
    print("Finite values:", finite_ok)
    print("Unit norms:", norms_ok)
    print("Metadata valid:", metadata_ok)

    assert len(records) == len(chunks)
    assert len(ids) == len(actual_ids), "Duplicate chunk IDs"
    assert actual_ids == expected_ids, "Chunk ID mismatch"
    assert dimensions_ok
    assert finite_ok
    assert norms_ok
    assert metadata_ok

print("\nSTATUS: ALL FOUR MODELS PASSED")
