import csv
import json
import math
from collections import defaultdict
from pathlib import Path

BASE = Path("phase5/results/retrieval_pilot_v1")
RANKINGS_FILE = BASE / "retrieval_rankings.jsonl"
JUDGMENTS_FILE = BASE / "pooled_relevance_review.csv"
OUTPUT_DIR = Path("phase5/results/retrieval_evaluation_v1")

MODELS = [
    "bge-m3",
    "qwen3-embedding-0.6b",
    "nomic-embed-text-v2-moe",
    "embeddinggemma",
]

K = 10
RELEVANT_GRADES = {1, 2}


def load_data():
    with RANKINGS_FILE.open(encoding="utf-8") as f:
        rankings = [json.loads(line) for line in f if line.strip()]

    with JUDGMENTS_FILE.open(encoding="utf-8-sig", newline="") as f:
        judgments = list(csv.DictReader(f))

    required = {
        "query_id", "language", "chunk_id", "approved_relevance"
    }
    if not judgments or not required.issubset(judgments[0]):
        raise ValueError("Judgment CSV schema is invalid.")

    relevance = {}
    languages = {}

    for row in judgments:
        key = (row["query_id"], row["chunk_id"])
        if key in relevance:
            raise ValueError(f"Duplicate judgment: {key}")

        grade = int(row["approved_relevance"])
        if grade not in (0, 1, 2):
            raise ValueError(f"Invalid relevance grade: {grade}")

        relevance[key] = grade
        languages[row["query_id"]] = row["language"]

    return rankings, relevance, languages


def dcg(grades):
    return sum(
        (2 ** grade - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(grades, start=1)
    )


def evaluate_query(model, query_id, records, relevance):
    records = sorted(records, key=lambda x: x["rank"])

    if len(records) != K or [r["rank"] for r in records] != list(range(1, K + 1)):
        raise ValueError(f"Invalid ranking depth/order: {model}, {query_id}")

    grades = []
    for row in records:
        key = (query_id, row["chunk_id"])
        if key not in relevance:
            raise ValueError(f"Missing pooled judgment: {key}")
        grades.append(relevance[key])

    relevant_total = sum(
        1 for (qid, _), grade in relevance.items()
        if qid == query_id and grade in RELEVANT_GRADES
    )

    relevant_top5 = sum(g in RELEVANT_GRADES for g in grades[:5])

    precision = relevant_top5 / 5
    recall = (
        relevant_top5 / relevant_total
        if relevant_total else None
    )

    reciprocal_rank = 0.0
    for rank, grade in enumerate(grades, start=1):
        if grade in RELEVANT_GRADES:
            reciprocal_rank = 1 / rank
            break

    ideal_grades = sorted(
        [
            grade for (qid, _), grade in relevance.items()
            if qid == query_id
        ],
        reverse=True
    )[:K]

    ideal_dcg = dcg(ideal_grades)
    ndcg = dcg(grades) / ideal_dcg if ideal_dcg else 0.0

    return {
        "model": model,
        "query_id": query_id,
        "precision_at_5": precision,
        "recall_at_5": recall,
        "mrr_at_10": reciprocal_rank,
        "ndcg_at_10": ndcg,
        "hit_at_1": int(grades[0] in RELEVANT_GRADES),
        "relevant_judged": relevant_total,
    }


def mean(values):
    return sum(values) / len(values) if values else None


def main():
    rankings, relevance, languages = load_data()

    print("Loaded rankings:", len(rankings))
    print("Loaded judgments:", len(relevance))

    grouped = defaultdict(list)
    for row in rankings:
        key = (row["model"], row["query_id"])
        grouped[key].append(row)

    expected = {
        (model, query_id)
        for model in MODELS
        for query_id in languages
    }

    if set(grouped) != expected:
        raise ValueError("Model/query coverage does not match expected 4 x 30.")

    if len(rankings) != 1200:
        raise ValueError("Expected exactly 1200 ranking records.")

    results = []

    for model in MODELS:
        for query_id in sorted(languages):
            results.append(
                evaluate_query(
                    model,
                    query_id,
                    grouped[(model, query_id)],
                    relevance,
                )
            )

    metrics = [
        "precision_at_5",
        "recall_at_5",
        "mrr_at_10",
        "ndcg_at_10",
        "hit_at_1",
    ]

    summary = []

    for model in MODELS:
        subset = [r for r in results if r["model"] == model]
        row = {
            "model": model,
            "queries": len(subset),
            "recall_queries_evaluated": sum(
                r["recall_at_5"] is not None for r in subset
            ),
        }

        for metric in metrics:
            values = [
                r[metric] for r in subset
                if r[metric] is not None
            ]
            row[metric] = mean(values)

        summary.append(row)

    language_summary = []

    for model in MODELS:
        for language in sorted(set(languages.values())):
            subset = [
                r for r in results
                if r["model"] == model
                and languages[r["query_id"]] == language
            ]

            row = {
                "model": model,
                "language": language,
                "queries": len(subset),
            }

            for metric in metrics:
                values = [
                    r[metric] for r in subset
                    if r[metric] is not None
                ]
                row[metric] = mean(values)

            language_summary.append(row)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with (OUTPUT_DIR / "per_query_metrics.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    with (OUTPUT_DIR / "model_summary.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    with (OUTPUT_DIR / "language_summary.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(language_summary[0]))
        writer.writeheader()
        writer.writerows(language_summary)

    report = {
        "status": "PASS",
        "rankings": len(rankings),
        "judged_pairs": len(relevance),
        "queries": len(languages),
        "models": MODELS,
        "metrics": metrics,
        "methodology": {
            "relevant_grades": [1, 2],
            "ndcg_gain": "2^relevance - 1",
            "recall_zero_relevant": "Excluded from recall macro-average",
            "judgment_scope": "Union of all four models' pooled top-10 candidates",
            "latency": "Not recorded in the original pilot; unavailable",
        },
        "model_summary": summary,
        "language_summary": language_summary,
    }

    (OUTPUT_DIR / "evaluation_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n=== MODEL SUMMARY ===")
    for row in summary:
        print("\n", row)

    print("\nOutput directory:", OUTPUT_DIR)
    print("STATUS: PASS")


if __name__ == "__main__":
    main()
