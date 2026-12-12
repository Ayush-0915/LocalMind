import csv
import json
import random
from pathlib import Path
from collections import defaultdict

INPUT = Path("phase5/results/retrieval_evaluation_v1/per_query_metrics.csv")
OUTPUT = Path("phase5/results/retrieval_evaluation_v1/statistical_analysis")

MODEL_A = "nomic-embed-text-v2-moe"
MODEL_B = "embeddinggemma"

METRICS = [
    "precision_at_5",
    "recall_at_5",
    "ndcg_at_10",
]

BOOTSTRAPS = 10000
SEED = 20261212
TOLERANCE = 1e-12


def percentile(values, p):
    values = sorted(values)
    position = (len(values) - 1) * p
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    fraction = position - lower
    return values[lower] * (1 - fraction) + values[upper] * fraction


def mean(values):
    return sum(values) / len(values)


def load_results():
    with INPUT.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    required = {
        "model", "query_id", *METRICS
    }
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Per-query metrics CSV schema is invalid.")

    data = {}

    for row in rows:
        model = row["model"]
        query_id = row["query_id"]

        if model not in (MODEL_A, MODEL_B):
            continue

        if len(query_id) < 3 or not query_id[-2:].isdigit():
            raise ValueError(f"Unexpected query ID: {query_id}")

        key = (model, query_id)
        if key in data:
            raise ValueError(f"Duplicate result: {key}")

        data[key] = {
            metric: float(row[metric])
            for metric in METRICS
        }

    expected_ids = {
        f"{prefix}{i:02d}"
        for prefix in ("en", "hi", "hx")
        for i in range(1, 11)
    }

    for model in (MODEL_A, MODEL_B):
        actual = {
            query_id for m, query_id in data if m == model
        }
        if actual != expected_ids:
            raise ValueError(
                f"Unexpected query coverage for {model}: "
                f"missing={sorted(expected_ids - actual)}, "
                f"extra={sorted(actual - expected_ids)}"
            )

    return data, expected_ids


def main():
    random.seed(SEED)
    data, query_ids = load_results()

    clusters = defaultdict(list)

    for query_id in sorted(query_ids):
        cluster_id = query_id[-2:]
        clusters[cluster_id].append(query_id)

    if len(clusters) != 10 or any(len(v) != 3 for v in clusters.values()):
        raise ValueError("Expected 10 clusters with 3 language variants each.")

    output_rows = []
    cluster_differences = {}

    for metric in METRICS:
        differences = {}

        for cluster_id, ids in sorted(clusters.items()):
            values_a = [
                data[(MODEL_A, qid)][metric] for qid in ids
            ]
            values_b = [
                data[(MODEL_B, qid)][metric] for qid in ids
            ]

            differences[cluster_id] = mean(values_a) - mean(values_b)

        cluster_differences[metric] = differences

        observed = mean(list(differences.values()))
        bootstrap_values = []

        cluster_ids = list(differences)

        for _ in range(BOOTSTRAPS):
            sampled = [
                random.choice(cluster_ids)
                for _ in range(len(cluster_ids))
            ]
            bootstrap_values.append(
                mean([differences[cid] for cid in sampled])
            )

        ci_low = percentile(bootstrap_values, 0.025)
        ci_high = percentile(bootstrap_values, 0.975)

        cluster_wins = sum(
            value > TOLERANCE for value in differences.values()
        )
        cluster_losses = sum(
            value < -TOLERANCE for value in differences.values()
        )
        cluster_ties = len(differences) - cluster_wins - cluster_losses

        query_diffs = []
        for query_id in sorted(query_ids):
            query_diffs.append(
                data[(MODEL_A, query_id)][metric]
                - data[(MODEL_B, query_id)][metric]
            )

        query_wins = sum(x > TOLERANCE for x in query_diffs)
        query_losses = sum(x < -TOLERANCE for x in query_diffs)
        query_ties = len(query_diffs) - query_wins - query_losses

        output_rows.append({
            "metric": metric,
            "comparison": f"{MODEL_A} minus {MODEL_B}",
            "mean_paired_difference": observed,
            "ci_95_lower": ci_low,
            "ci_95_upper": ci_high,
            "cluster_wins": cluster_wins,
            "cluster_ties": cluster_ties,
            "cluster_losses": cluster_losses,
            "query_wins": query_wins,
            "query_ties": query_ties,
            "query_losses": query_losses,
            "bootstrap_resamples": BOOTSTRAPS,
        })

    OUTPUT.mkdir(parents=True, exist_ok=True)

    with (OUTPUT / "paired_bootstrap_summary.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    cluster_rows = []
    for metric, differences in cluster_differences.items():
        for cluster_id, difference in sorted(differences.items()):
            cluster_rows.append({
                "information_need": cluster_id,
                "metric": metric,
                "model_a": MODEL_A,
                "model_b": MODEL_B,
                "paired_difference": difference,
            })

    with (OUTPUT / "cluster_level_differences.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(cluster_rows[0]))
        writer.writeheader()
        writer.writerows(cluster_rows)

    language_rows = []
    language_prefixes = {
        "English": "en",
        "Hindi": "hi",
        "Hinglish": "hx",
    }

    for language, prefix in language_prefixes.items():
        ids = sorted(qid for qid in query_ids if qid.startswith(prefix))

        for metric in METRICS:
            a = mean([data[(MODEL_A, qid)][metric] for qid in ids])
            b = mean([data[(MODEL_B, qid)][metric] for qid in ids])

            language_rows.append({
                "language": language,
                "metric": metric,
                "n_queries": len(ids),
                MODEL_A: a,
                MODEL_B: b,
                "difference_a_minus_b": a - b,
            })

    with (OUTPUT / "language_paired_comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(language_rows[0]))
        writer.writeheader()
        writer.writerows(language_rows)

    report = {
        "status": "PASS",
        "comparison": f"{MODEL_A} minus {MODEL_B}",
        "independent_clusters": len(clusters),
        "language_variants_per_cluster": 3,
        "total_query_variants": len(query_ids),
        "bootstrap_resamples": BOOTSTRAPS,
        "random_seed": SEED,
        "confidence_interval": "95% percentile cluster bootstrap",
        "metrics": output_rows,
        "interpretation": (
            "Positive difference favors Nomic; negative difference "
            "favors EmbeddingGemma. Confidence intervals are descriptive "
            "uncertainty estimates based on only 10 information-need clusters."
        ),
        "limitations": [
            "Only 10 underlying information needs.",
            "Language variants are kept together within each bootstrap cluster.",
            "Results apply to the evaluated PDF corpus and query set.",
            "Bootstrap intervals are not proof of generalization.",
        ],
    }

    (OUTPUT / "paired_bootstrap_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("=== PAIRED CLUSTER BOOTSTRAP ===")
    print("Model A:", MODEL_A)
    print("Model B:", MODEL_B)
    print("Information-need clusters:", len(clusters))
    print("Language variants per cluster: 3")
    print("Bootstrap resamples:", BOOTSTRAPS)

    for row in output_rows:
        print("\nMetric:", row["metric"])
        print("Mean paired difference:", round(row["mean_paired_difference"], 6))
        print(
            "95% CI:",
            round(row["ci_95_lower"], 6),
            "to",
            round(row["ci_95_upper"], 6),
        )
        print(
            "Cluster wins/ties/losses:",
            row["cluster_wins"],
            row["cluster_ties"],
            row["cluster_losses"],
        )
        print(
            "Query wins/ties/losses:",
            row["query_wins"],
            row["query_ties"],
            row["query_losses"],
        )

    print("\nOutput directory:", OUTPUT)
    print("STATUS: PASS")


if __name__ == "__main__":
    main()
