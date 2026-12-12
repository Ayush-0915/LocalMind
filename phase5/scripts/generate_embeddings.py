import json
import math
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
INPUT = ROOT / "chunks/chunks.jsonl"
OUTPUT = ROOT / "embeddings"

API_URL = "http://127.0.0.1:11434/api/embed"

MODELS = {
    "bge-m3": {
        "model": "bge-m3:latest",
        "dimensions": 1024,
        "format": lambda text: text
    },
    "qwen3-embedding-0.6b": {
        "model": "qwen3-embedding:0.6b",
        "dimensions": 1024,
        "format": lambda text: text
    },
    "nomic-embed-text-v2-moe": {
        "model": "nomic-embed-text-v2-moe:latest",
        "dimensions": 768,
        "format": lambda text: "search_document: " + text
    },
    "embeddinggemma": {
        "model": "embeddinggemma:latest",
        "dimensions": 768,
        "format": lambda text: "title: none | text: " + text
    }
}

def post_json(url, payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read().decode("utf-8"))

def main():
    if not INPUT.exists():
        raise FileNotFoundError(INPUT)

    chunks = [
        json.loads(line)
        for line in INPUT.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    OUTPUT.mkdir(parents=True, exist_ok=True)

    print("Input chunks:", len(chunks))
    print("Models:", len(MODELS))

    all_stats = []

    for key, config in MODELS.items():
        print("\n" + "=" * 65)
        print("MODEL:", config["model"])
        print("=" * 65)

        model_output = OUTPUT / key
        model_output.mkdir(parents=True, exist_ok=True)

        output_file = model_output / "embeddings.jsonl"
        stats_file = model_output / "embedding_stats.json"

        formatted_inputs = [
            config["format"](chunk["text"])
            for chunk in chunks
        ]

        payload = {
            "model": config["model"],
            "input": formatted_inputs,
            "keep_alive": "0"
        }

        start = time.perf_counter()

        try:
            result = post_json(API_URL, payload)
        except Exception as exc:
            print("ERROR:", repr(exc))
            raise

        elapsed = time.perf_counter() - start
        vectors = result.get("embeddings", [])

        if len(vectors) != len(chunks):
            raise ValueError(
                f"Expected {len(chunks)} vectors, got {len(vectors)}"
            )

        records = []
        norms = []

        for chunk, vector in zip(chunks, vectors):
            if len(vector) != config["dimensions"]:
                raise ValueError(
                    f"{config['model']}: expected "
                    f"{config['dimensions']} dimensions, "
                    f"got {len(vector)}"
                )

            if not all(
                isinstance(value, (int, float)) and math.isfinite(value)
                for value in vector
            ):
                raise ValueError("Invalid or non-finite vector value")

            norm = math.sqrt(sum(value * value for value in vector))
            norms.append(norm)

            records.append({
                "chunk_id": chunk["chunk_id"],
                "document": chunk["document"],
                "page": chunk["page"],
                "extraction_method": chunk["extraction_method"],
                "model": config["model"],
                "dimensions": len(vector),
                "embedding": vector
            })

        with output_file.open("w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record) + "\n")

        stats = {
            "model": config["model"],
            "dimensions": config["dimensions"],
            "chunk_count": len(chunks),
            "elapsed_seconds": round(elapsed, 4),
            "chunks_per_second": round(len(chunks) / elapsed, 4),
            "average_vector_norm": round(sum(norms) / len(norms), 6),
            "minimum_vector_norm": round(min(norms), 6),
            "maximum_vector_norm": round(max(norms), 6),
            "status": "PASS",
            "output": str(output_file)
        }

        stats_file.write_text(
            json.dumps(stats, indent=2),
            encoding="utf-8"
        )

        all_stats.append(stats)

        print("Vectors:", len(vectors))
        print("Dimensions:", config["dimensions"])
        print("Elapsed seconds:", stats["elapsed_seconds"])
        print("Chunks/sec:", stats["chunks_per_second"])
        print("Average vector norm:", stats["average_vector_norm"])
        print("STATUS: PASS")

    summary_file = OUTPUT / "all_models_summary.json"
    summary_file.write_text(
        json.dumps(all_stats, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("ALL MODELS COMPLETED")
    print("Summary:", summary_file)
    print("STATUS: PASS")

if __name__ == "__main__":
    main()
