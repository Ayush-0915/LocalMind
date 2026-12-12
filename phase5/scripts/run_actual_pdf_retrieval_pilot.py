import csv
import json
import math
import urllib.request
from pathlib import Path
from collections import defaultdict

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
EMBEDDINGS = ROOT / "embeddings"
CHUNKS_FILE = ROOT / "chunks/chunks.jsonl"
QUERIES_FILE = ROOT / "evaluation_queries_v1.json"
OUTPUT = Path("phase5/results/retrieval_pilot_v1")

OLLAMA_URL = "http://127.0.0.1:11434/api/embed"
TOP_K = 10

MODELS = {
    "bge-m3": {
        "ollama": "bge-m3",
        "folder": "bge-m3",
        "format": lambda q: q,
    },
    "qwen3-embedding-0.6b": {
        "ollama": "qwen3-embedding:0.6b",
        "folder": "qwen3-embedding-0.6b",
        "format": lambda q: (
            "Instruct: Given an academic search query, retrieve "
            "relevant passages that answer the query\n"
            f"Query: {q}"
        ),
    },
    "nomic-embed-text-v2-moe": {
        "ollama": "nomic-embed-text-v2-moe",
        "folder": "nomic-embed-text-v2-moe",
        "format": lambda q: "search_query: " + q,
    },
    "embeddinggemma": {
        "ollama": "embeddinggemma",
        "folder": "embeddinggemma",
        "format": lambda q: "task: search result | query: " + q,
    },
}


def read_jsonl(path):
    records = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records


def embed_queries(model_name, texts):
    payload = json.dumps({
        "model": model_name,
        "input": texts,
        "truncate": False,
        "keep_alive": "0"
    }).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))

    vectors = result.get("embeddings")
    if not vectors or len(vectors) != len(texts):
        raise RuntimeError(
            f"Unexpected embedding response from {model_name}"
        )

    return vectors


def cosine_similarity(a, b):
    if len(a) != len(b):
        raise ValueError("Embedding dimensions do not match")

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Zero-norm embedding detected")

    return dot / (norm_a * norm_b)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    queries_data = json.loads(
        QUERIES_FILE.read_text(encoding="utf-8")
    )
    queries = queries_data["queries"]
    chunks = read_jsonl(CHUNKS_FILE)

    assert len(queries) == 30, "Expected 30 approved queries"
    assert len(chunks) == 26, "Expected 26 document chunks"
    assert queries_data["ground_truth_status"] == "USER_APPROVED"

    chunk_by_id = {c["chunk_id"]: c for c in chunks}
    assert len(chunk_by_id) == len(chunks), "Duplicate chunk IDs"

    # Preserve the approved labels for already reviewed candidates.
    approved = {}
    for query in queries:
        approved[query["query_id"]] = {
            item["chunk_id"]: item["relevance"]
            for item in query["relevance_judgments"]
        }

    all_rankings = []
    pooled = defaultdict(dict)
    model_summaries = []

    for model_key, config in MODELS.items():
        print(f"\n{'=' * 65}")
        print("MODEL:", model_key)

        vector_file = (
            EMBEDDINGS / config["folder"] / "embeddings.jsonl"
        )
        if not vector_file.exists():
            raise FileNotFoundError(vector_file)

        doc_vectors = read_jsonl(vector_file)
        doc_by_id = {r["chunk_id"]: r for r in doc_vectors}

        if set(doc_by_id) != set(chunk_by_id):
            raise ValueError(
                f"Chunk ID mismatch for {model_key}"
            )

        dimensions = {
            len(r["embedding"]) for r in doc_vectors
        }
        if len(dimensions) != 1:
            raise ValueError("Inconsistent document dimensions")

        dimension = next(iter(dimensions))
        for record in doc_vectors:
            if len(record["embedding"]) != dimension:
                raise ValueError("Invalid document vector dimension")
            if not all(math.isfinite(x) for x in record["embedding"]):
                raise ValueError("Non-finite document vector")

        formatted_queries = [
            config["format"](q["query"]) for q in queries
        ]

        query_vectors = embed_queries(
            config["ollama"], formatted_queries
        )

        if len(query_vectors) != len(queries):
            raise ValueError("Query count mismatch")

        model_hit_count = 0

        for query, query_vector in zip(queries, query_vectors):
            if len(query_vector) != dimension:
                raise ValueError(
                    f"Dimension mismatch for {model_key}, "
                    f"query {query['query_id']}"
                )

            if not all(math.isfinite(x) for x in query_vector):
                raise ValueError("Non-finite query vector")

            ranked = []
            for chunk_id, doc_record in doc_by_id.items():
                score = cosine_similarity(
                    query_vector, doc_record["embedding"]
                )
                ranked.append((chunk_id, score))

            ranked.sort(key=lambda item: item[1], reverse=True)
            top_results = ranked[:TOP_K]

            if any(cid in approved[query["query_id"]]
                   for cid, _ in top_results):
                model_hit_count += 1

            for rank, (chunk_id, score) in enumerate(
                top_results, start=1
            ):
                chunk = chunk_by_id[chunk_id]
                existing_grade = approved[query["query_id"]].get(
                    chunk_id
                )

                row = {
                    "model": model_key,
                    "query_id": query["query_id"],
                    "language": query["language"],
                    "query": query["query"],
                    "rank": rank,
                    "chunk_id": chunk_id,
                    "score": score,
                    "document": chunk["document"],
                    "page": chunk["page"],
                    "word_count": chunk["word_count"],
                    "existing_approved_relevance": existing_grade,
                }

                all_rankings.append(row)

                previous = pooled[query["query_id"]].get(chunk_id)
                if previous is None:
                    pooled[query["query_id"]][chunk_id] = {
                        "query_id": query["query_id"],
                        "language": query["language"],
                        "query": query["query"],
                        "chunk_id": chunk_id,
                        "document": chunk["document"],
                        "page": chunk["page"],
                        "chunk_text": chunk["text"],
                        "best_rank": rank,
                        "best_score": score,
                        "retrieved_by": [model_key],
                        "approved_relevance": existing_grade,
                        "review_status": (
                            "already_approved"
                            if existing_grade is not None
                            else "pending_manual_review"
                        ),
                    }
                else:
                    previous["best_rank"] = min(
                        previous["best_rank"], rank
                    )
                    previous["best_score"] = max(
                        previous["best_score"], score
                    )
                    if model_key not in previous["retrieved_by"]:
                        previous["retrieved_by"].append(model_key)

        model_summaries.append({
            "model": model_key,
            "dimensions": dimension,
            "queries_embedded": len(query_vectors),
            "chunks_ranked_per_query": len(chunks),
            "top_k": TOP_K,
            "queries_with_any_approved_candidate_in_top10": model_hit_count,
        })

        print("Dimensions:", dimension)
        print("Queries embedded:", len(query_vectors))
        print("Chunks ranked per query:", len(chunks))
        print("Status: PASS")

    # Save full rankings.
    rankings_path = OUTPUT / "retrieval_rankings.jsonl"
    with rankings_path.open("w", encoding="utf-8") as f:
        for row in all_rankings:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Save pooled judgments for human review.
    pool_rows = []
    for query_id in pooled:
        for row in pooled[query_id].values():
            row["retrieved_by"] = "; ".join(row["retrieved_by"])
            pool_rows.append(row)

    pool_rows.sort(
        key=lambda r: (r["query_id"], r["best_rank"], r["chunk_id"])
    )

    pool_path = OUTPUT / "pooled_relevance_review.csv"
    with pool_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id", "language", "query", "chunk_id",
                "document", "page", "best_rank", "best_score",
                "retrieved_by", "approved_relevance",
                "review_status", "chunk_text"
            ]
        )
        writer.writeheader()
        writer.writerows(pool_rows)

    summary_path = OUTPUT / "retrieval_pilot_summary.json"
    summary_path.write_text(
        json.dumps({
            "status": "PASS",
            "queries": len(queries),
            "chunks": len(chunks),
            "models": model_summaries,
            "ranking_records": len(all_rankings),
            "unique_query_chunk_pairs_in_pool": len(pool_rows),
            "pool_pending_review": sum(
                r["review_status"] == "pending_manual_review"
                for r in pool_rows
            ),
            "note": (
                "Pilot rankings only. Do not calculate official "
                "retrieval metrics until pooled relevance judgments "
                "have been reviewed."
            )
        }, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\n{'=' * 65}")
    print("Queries:", len(queries))
    print("Chunks:", len(chunks))
    print("Models:", len(MODELS))
    print("Ranking records:", len(all_rankings))
    print("Unique pooled query-chunk pairs:", len(pool_rows))
    print("New judgments pending:", sum(
        r["review_status"] == "pending_manual_review"
        for r in pool_rows
    ))
    print("Rankings:", rankings_path)
    print("Review pool:", pool_path)
    print("Summary:", summary_path)
    print("STATUS: PASS - RETRIEVAL PILOT COMPLETED")


if __name__ == "__main__":
    main()
