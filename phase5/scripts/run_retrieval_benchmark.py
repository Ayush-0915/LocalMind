import json
import csv
import math
import time
import urllib.request
import urllib.error
from pathlib import Path
from collections import defaultdict

BASE_URL = "http://127.0.0.1:11434"
DATASET_PATH = Path("phase5/benchmark_data/bilingual_retrieval_v1.json")
OUTPUT_DIR = Path("phase5/results/retrieval_benchmark_v1")

TRANSLATION_MODEL = "phi3:mini"

MODELS = [
    "bge-m3",
    "qwen3-embedding:0.6b",
    "nomic-embed-text-v2-moe",
    "embeddinggemma"
]

TASK_INSTRUCTION = (
    "Given a search query, retrieve relevant passages "
    "that answer the query"
)

def api_post(endpoint, payload, timeout=300):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        BASE_URL + endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {details}") from exc

def translate_query(query):
    prompt = f"""
Translate the following user question into clear English.

Rules:
- Preserve the original meaning exactly.
- Preserve technical terms, abbreviations and algorithm names.
- Do not answer the question.
- Do not explain anything.
- Return only the English translation.

Question:
{query}

English translation:
""".strip()

    response = api_post(
        "/api/generate",
        {
            "model": TRANSLATION_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "0",
            "options": {
                "temperature": 0,
                "num_predict": 128
            }
        }
    )

    translated = response.get("response", "").strip()

    if not translated:
        raise RuntimeError(f"Empty translation for: {query}")

    return translated

def document_input(model, document):
    text = document["text"]
    title = document["title"]

    if model == "nomic-embed-text-v2-moe":
        return "search_document: " + text

    if model == "embeddinggemma":
        return f"title: {title} | text: {text}"

    return text

def query_input(model, query):
    if model == "nomic-embed-text-v2-moe":
        return "search_query: " + query

    if model == "embeddinggemma":
        return "task: search result | query: " + query

    if model == "qwen3-embedding:0.6b":
        return (
            f"Instruct: {TASK_INSTRUCTION}\n"
            f"Query: {query}"
        )

    return query

def get_embeddings(model, texts, keep_alive="5m"):
    start = time.perf_counter()

    response = api_post(
        "/api/embed",
        {
            "model": model,
            "input": texts,
            "keep_alive": keep_alive,
            "truncate": False
        }
    )

    elapsed = time.perf_counter() - start
    vectors = response.get("embeddings", [])

    if len(vectors) != len(texts):
        raise RuntimeError(
            f"{model}: expected {len(texts)} vectors, got {len(vectors)}"
        )

    if not vectors or not vectors[0]:
        raise RuntimeError(f"{model}: empty embedding response")

    dimensions = len(vectors[0])

    for vector in vectors:
        if len(vector) != dimensions:
            raise RuntimeError(f"{model}: inconsistent vector dimensions")

        if not all(math.isfinite(x) for x in vector):
            raise RuntimeError(f"{model}: non-finite vector values")

    return vectors, elapsed, dimensions

def cosine_similarity(a, b):
    # Ollama returned normalized vectors in the initial validation.
    # Calculate cosine defensively in case that changes.
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)

def score_query(query, vector, document_vectors, documents):
    ranked = []

    for document, doc_vector in zip(documents, document_vectors):
        score = cosine_similarity(vector, doc_vector)
        ranked.append((document["id"], score))

    ranked.sort(key=lambda item: item[1], reverse=True)

    relevant = set(query["relevant_doc_ids"])
    rank = None

    for position, (doc_id, _) in enumerate(ranked, start=1):
        if doc_id in relevant:
            rank = position
            break

    recall5 = 1.0 if rank is not None and rank <= 5 else 0.0
    mrr10 = 1.0 / rank if rank is not None and rank <= 10 else 0.0

    ndcg10 = 0.0
    if rank is not None and rank <= 10:
        ndcg10 = 1.0 / math.log2(rank + 1)

    return {
        "query_id": query["id"],
        "language": query["language"],
        "query": query["query"],
        "retrieval_query": query["_retrieval_query"],
        "relevant_doc_ids": list(relevant),
        "retrieved_doc_ids": [item[0] for item in ranked],
        "relevant_rank": rank,
        "recall_at_5": recall5,
        "mrr_at_10": mrr10,
        "ndcg_at_10": ndcg10,
        "top_5": [
            {"document_id": doc_id, "similarity": round(score, 6)}
            for doc_id, score in ranked[:5]
        ]
    }

def main():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    documents = dataset["documents"]
    queries = dataset["queries"]

    print("\n========== LOCALMIND RETRIEVAL BENCHMARK ==========")
    print(f"Documents: {len(documents)}")
    print(f"Queries: {len(queries)}")
    print(f"Models: {len(MODELS)}")
    print("Approaches: direct, translation-assisted")

    # ------------------------------------------------
    # PHASE A: Translate Hindi and Hinglish queries
    # ------------------------------------------------

    translation_cache = {}
    translation_file = OUTPUT_DIR / "translations.json"

    if translation_file.exists():
        translation_cache = json.loads(
            translation_file.read_text(encoding="utf-8")
        )

    translation_start = time.perf_counter()

    non_english = [
        q for q in queries
        if q["language"] in ("hindi", "hinglish")
    ]

    print("\n========== PHASE A: LOCAL TRANSLATION ==========")

    for index, query in enumerate(non_english, start=1):
        query_id = query["id"]

        if query_id not in translation_cache:
            print(f"[{index}/{len(non_english)}] Translating {query_id}")

            translation_cache[query_id] = translate_query(
                query["query"]
            )

            translation_file.write_text(
                json.dumps(
                    translation_cache,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

        print(f"  Original: {query['query']}")
        print(f"  English:  {translation_cache[query_id]}")

    translation_elapsed = time.perf_counter() - translation_start

    # ------------------------------------------------
    # PHASE B: Prepare both retrieval approaches
    # ------------------------------------------------

    approaches = {
        "direct": [],
        "translation_assisted": []
    }

    for query in queries:
        direct = dict(query)
        direct["_retrieval_query"] = query["query"]
        approaches["direct"].append(direct)

        assisted = dict(query)

        if query["language"] == "english":
            assisted["_retrieval_query"] = query["query"]
        else:
            assisted["_retrieval_query"] = translation_cache[
                query["id"]
            ]

        approaches["translation_assisted"].append(assisted)

    # ------------------------------------------------
    # PHASE C: Model-by-model retrieval
    # ------------------------------------------------

    all_results = []
    model_summaries = []

    for model_index, model in enumerate(MODELS, start=1):
        print(
            f"\n========== MODEL {model_index}/{len(MODELS)}: "
            f"{model} =========="
        )

        doc_inputs = [
            document_input(model, doc)
            for doc in documents
        ]

        doc_vectors, doc_time, dimensions = get_embeddings(
            model,
            doc_inputs,
            keep_alive="5m"
        )

        print(f"Document dimensions: {dimensions}")
        print(f"Document embedding time: {doc_time:.3f}s")

        for approach_name, approach_queries in approaches.items():
            print(f"\n--- {approach_name.upper()} ---")

            prepared_queries = [
                query_input(model, q["_retrieval_query"])
                for q in approach_queries
            ]

            query_vectors, query_time, query_dimensions = get_embeddings(
                model,
                prepared_queries,
                keep_alive="0"
            )

            if query_dimensions != dimensions:
                raise RuntimeError(
                    f"{model}: document/query dimension mismatch"
                )

            per_query_time = query_time / len(queries)

            print(f"Query embedding time: {query_time:.3f}s")

            for query, vector in zip(approach_queries, query_vectors):
                result = score_query(
                    query,
                    vector,
                    doc_vectors,
                    documents
                )

                result["model"] = model
                result["approach"] = approach_name
                result["dimensions"] = dimensions
                result["document_embedding_seconds"] = round(doc_time, 6)
                result["query_embedding_batch_seconds"] = round(
                    query_time, 6
                )
                result["average_query_embedding_seconds"] = round(
                    per_query_time, 6
                )

                all_results.append(result)

            # Unload model explicitly after this model's runs.
            print(
                f"Completed {model} / {approach_name}: "
                f"{len(approach_queries)} queries"
            )

        # Aggregate summary for this model.
        model_summaries.append({
            "model": model,
            "dimensions": dimensions,
            "document_embedding_seconds": round(doc_time, 6)
        })

    # ------------------------------------------------
    # PHASE D: Aggregate metrics
    # ------------------------------------------------

    groups = defaultdict(list)

    for result in all_results:
        key = (
            result["model"],
            result["approach"],
            result["language"]
        )
        groups[key].append(result)

    summaries = []

    for (model, approach, language), records in sorted(groups.items()):
        count = len(records)

        summaries.append({
            "model": model,
            "approach": approach,
            "language": language,
            "query_count": count,
            "recall_at_5": round(
                sum(r["recall_at_5"] for r in records) / count, 4
            ),
            "mrr_at_10": round(
                sum(r["mrr_at_10"] for r in records) / count, 4
            ),
            "ndcg_at_10": round(
                sum(r["ndcg_at_10"] for r in records) / count, 4
            )
        })

    overall_groups = defaultdict(list)

    for result in all_results:
        overall_groups[
            (result["model"], result["approach"])
        ].append(result)

    overall = []

    for (model, approach), records in sorted(overall_groups.items()):
        count = len(records)

        overall.append({
            "model": model,
            "approach": approach,
            "query_count": count,
            "recall_at_5": round(
                sum(r["recall_at_5"] for r in records) / count, 4
            ),
            "mrr_at_10": round(
                sum(r["mrr_at_10"] for r in records) / count, 4
            ),
            "ndcg_at_10": round(
                sum(r["ndcg_at_10"] for r in records) / count, 4
            )
        })

    # ------------------------------------------------
    # PHASE E: Save all outputs
    # ------------------------------------------------

    details_path = OUTPUT_DIR / "retrieval_details.json"
    summary_path = OUTPUT_DIR / "retrieval_summary.json"
    csv_path = OUTPUT_DIR / "retrieval_summary.csv"
    overall_path = OUTPUT_DIR / "retrieval_overall.csv"

    details_path.write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    summary = {
        "benchmark": "LocalMind Bilingual Retrieval Benchmark",
        "dataset": str(DATASET_PATH),
        "document_count": len(documents),
        "query_count": len(queries),
        "models": model_summaries,
        "translation_model": TRANSLATION_MODEL,
        "translation_seconds": round(translation_elapsed, 6),
        "language_metrics": summaries,
        "overall_metrics": overall,
        "notes": [
            "Controlled 10-document synthetic academic corpus.",
            "One relevant document per query.",
            "Recall@5, MRR@10 and nDCG@10 use the manually assigned labels.",
            "Translation-assisted English queries are unchanged.",
            "Translation quality has not yet been independently human-verified.",
            "Embedding and translation latency are not full application latency."
        ]
    }

    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(summaries[0].keys())
        )
        writer.writeheader()
        writer.writerows(summaries)

    with overall_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(overall[0].keys())
        )
        writer.writeheader()
        writer.writerows(overall)

    # ------------------------------------------------
    # PHASE F: Final validation and display
    # ------------------------------------------------

    expected = len(MODELS) * 2 * len(queries)

    assert len(all_results) == expected, (
        f"Expected {expected} results, got {len(all_results)}"
    )

    print("\n========== OVERALL RETRIEVAL RESULTS ==========")

    for row in overall:
        print(
            f"{row['model']:27} "
            f"{row['approach']:23} "
            f"R@5={row['recall_at_5']:.4f} "
            f"MRR@10={row['mrr_at_10']:.4f} "
            f"nDCG@10={row['ndcg_at_10']:.4f}"
        )

    print("\n========== LANGUAGE RESULTS ==========")

    for row in summaries:
        print(
            f"{row['model']:27} "
            f"{row['approach']:23} "
            f"{row['language']:9} "
            f"R@5={row['recall_at_5']:.4f} "
            f"MRR={row['mrr_at_10']:.4f}"
        )

    print("\n========== OUTPUT VALIDATION ==========")
    print(f"Expected result records: {expected}")
    print(f"Actual result records:   {len(all_results)}")
    print(f"Translation time:        {translation_elapsed:.2f}s")
    print(f"Details:  {details_path}")
    print(f"Summary:  {summary_path}")
    print(f"CSV:      {csv_path}")
    print(f"Overall:  {overall_path}")
    print("STATUS: PASS")

if __name__ == "__main__":
    main()
