import json
from pathlib import Path

root = Path("phase5/benchmark_data/actual_pdf_v1")

files = {
    "Evaluation queries": root / "evaluation_queries_v1.json",
    "Chunks": root / "chunks/chunks.jsonl",
    "BGE-M3 embeddings": root / "embeddings/bge-m3/embeddings.jsonl",
    "Qwen3 embeddings": root / "embeddings/qwen3-embedding:0.6b/embeddings.jsonl",
    "Nomic embeddings": root / "embeddings/nomic-embed-text-v2-moe/embeddings.jsonl",
    "EmbeddingGemma embeddings": root / "embeddings/embeddinggemma/embeddings.jsonl",
}

for name, path in files.items():
    print(f"\n{'=' * 65}")
    print(name)
    print("Path:", path)
    print("Exists:", path.exists())

    if not path.exists():
        continue

    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        print("Top-level keys:", list(data.keys()))
        print("First query keys:", list(data["queries"][0].keys()))
        print("First query:", json.dumps(data["queries"][0], ensure_ascii=False)[:900])

    elif path.suffix == ".jsonl":
        lines = [
            line for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        print("Records:", len(lines))
        if lines:
            record = json.loads(lines[0])
            print("First record keys:", list(record.keys()))
            for key, value in record.items():
                if isinstance(value, list):
                    print(f"{key}: list length={len(value)}")
                elif isinstance(value, str):
                    print(f"{key}: {value[:180]}")
                else:
                    print(f"{key}: {value}")
