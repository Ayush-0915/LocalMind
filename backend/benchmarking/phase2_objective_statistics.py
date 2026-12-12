import csv
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE = BASE / "objective_reconciliation_306.csv"
OUTPUT_JSON = BASE / "phase2_objective_statistical_validation.json"
OUTPUT_CSV = BASE / "phase2_objective_repetition_analysis.csv"

BOOTSTRAP_ITERATIONS = 10000
RANDOM_SEED = 20261212

def parse_bool(value):
    if isinstance(value, bool):
        return value
    value = str(value).strip().lower()
    if value == "true":
        return True
    if value == "false":
        return False
    raise ValueError(f"Invalid correctness value: {value}")

def percentile(values, p):
    values = sorted(values)
    position = (len(values) - 1) * p
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    fraction = position - lower
    return values[lower] * (1 - fraction) + values[upper] * fraction

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

if len(records) != 306:
    raise ValueError(f"Expected 306 records, found {len(records)}")

# Parse and validate records.
for r in records:
    r["repetition"] = int(r["repetition"])
    r["final_correct"] = parse_bool(r["final_correct"])

models = sorted({r["model"] for r in records})
repetitions = sorted({r["repetition"] for r in records})

if len(models) != 3 or repetitions != [1, 2, 3]:
    raise ValueError("Unexpected model or repetition distribution.")

# Validate unique model-question-repetition keys.
keys = [
    (r["model"], r["question_id"], r["repetition"])
    for r in records
]

if len(keys) != len(set(keys)):
    raise ValueError("Duplicate model/question/repetition records found.")

by_model = defaultdict(list)
by_model_rep = defaultdict(list)
by_model_category = defaultdict(list)
by_model_question = defaultdict(list)

for r in records:
    by_model[r["model"]].append(r)
    by_model_rep[(r["model"], r["repetition"])].append(r)
    by_model_category[(r["model"], r["evaluation_type"])].append(r)
    by_model_question[(r["model"], r["question_id"])].append(r)

rng = random.Random(RANDOM_SEED)

results = {
    "methodology": {
        "source": SOURCE.name,
        "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
        "random_seed": RANDOM_SEED,
        "confidence_level": 0.95,
        "bootstrap_unit": "question_id cluster within each model",
        "repetitions": 3,
        "interpretation": (
            "Hybrid reconciled accuracy: human decisions for reviewed "
            "records and automated decisions for unflagged records."
        )
    },
    "total_records": len(records),
    "models": {}
}

repetition_rows = []

for model in models:
    model_records = by_model[model]

    if len(model_records) != 102:
        raise ValueError(f"{model}: expected 102 records.")

    question_ids = sorted({
        r["question_id"] for r in model_records
    })

    if len(question_ids) != 34:
        raise ValueError(
            f"{model}: expected 34 objective question IDs, "
            f"found {len(question_ids)}."
        )

    clusters = {}

    for qid in question_ids:
        cluster = by_model_question[(model, qid)]

        if len(cluster) != 3:
            raise ValueError(
                f"{model}/{qid}: expected 3 repetitions."
            )

        clusters[qid] = [
            r["final_correct"] for r in cluster
        ]

    # Repetition-wise results.
    repetition_results = []

    for rep in repetitions:
        rep_records = by_model_rep[(model, rep)]
        correct = sum(r["final_correct"] for r in rep_records)
        total = len(rep_records)
        accuracy = 100 * correct / total

        repetition_results.append({
            "repetition": rep,
            "correct": correct,
            "total": total,
            "accuracy_percent": round(accuracy, 4)
        })

        repetition_rows.append({
            "model": model,
            "repetition": rep,
            "correct": correct,
            "total": total,
            "accuracy_percent": round(accuracy, 4)
        })

    rep_scores = [
        x["accuracy_percent"] for x in repetition_results
    ]

    # Overall observed accuracy.
    total_correct = sum(r["final_correct"] for r in model_records)
    total = len(model_records)
    overall_accuracy = 100 * total_correct / total

    # Question-cluster bootstrap.
    bootstrap_scores = []

    for _ in range(BOOTSTRAP_ITERATIONS):
        sampled_ids = rng.choices(
            question_ids,
            k=len(question_ids)
        )

        sampled_correct = 0
        sampled_total = 0

        for qid in sampled_ids:
            sampled_correct += sum(clusters[qid])
            sampled_total += len(clusters[qid])

        bootstrap_scores.append(
            100 * sampled_correct / sampled_total
        )

    ci_low = percentile(bootstrap_scores, 0.025)
    ci_high = percentile(bootstrap_scores, 0.975)

    category_results = {}

    for category in sorted({
        r["evaluation_type"] for r in model_records
    }):
        subset = by_model_category[(model, category)]
        category_correct = sum(
            r["final_correct"] for r in subset
        )

        category_results[category] = {
            "correct": category_correct,
            "total": len(subset),
            "accuracy_percent": round(
                100 * category_correct / len(subset), 2
            )
        }

    results["models"][model] = {
        "correct": total_correct,
        "total": total,
        "accuracy_percent": round(overall_accuracy, 2),
        "repetition_mean_percent": round(
            statistics.mean(rep_scores), 2
        ),
        "repetition_std_dev_percentage_points": round(
            statistics.stdev(rep_scores), 2
        ),
        "cluster_bootstrap_95_ci_percent": {
            "lower": round(ci_low, 2),
            "upper": round(ci_high, 2)
        },
        "repetitions": repetition_results,
        "categories": category_results
    }

# Save detailed results.
with OUTPUT_JSON.open("w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

with OUTPUT_CSV.open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "model", "repetition", "correct",
            "total", "accuracy_percent"
        ]
    )
    writer.writeheader()
    writer.writerows(repetition_rows)

# Display report.
print("\n" + "=" * 75)
print("PHASE 2 — OBJECTIVE STATISTICAL VALIDATION")
print("=" * 75)

print("Total records:", len(records))
print("Models:", len(models))
print("Questions per model:", 34)
print("Repetitions:", repetitions)
print("Bootstrap iterations:", BOOTSTRAP_ITERATIONS)

for model, metrics in results["models"].items():
    print("\n" + "-" * 65)
    print(model)

    print(
        f"Overall accuracy: {metrics['correct']}/"
        f"{metrics['total']} = {metrics['accuracy_percent']}%"
    )

    print(
        "Repetition mean:",
        metrics["repetition_mean_percent"], "%"
    )

    print(
        "Repetition standard deviation:",
        metrics["repetition_std_dev_percentage_points"],
        "percentage points"
    )

    ci = metrics["cluster_bootstrap_95_ci_percent"]

    print(
        f"95% cluster bootstrap CI: "
        f"{ci['lower']}% – {ci['upper']}%"
    )

    print("\nRepetition breakdown:")

    for rep in metrics["repetitions"]:
        print(
            f"  Rep {rep['repetition']}: "
            f"{rep['correct']}/{rep['total']} "
            f"({rep['accuracy_percent']}%)"
        )

    print("\nCategory breakdown:")

    for category, data in metrics["categories"].items():
        print(
            f"  {category}: "
            f"{data['correct']}/{data['total']} "
            f"({data['accuracy_percent']}%)"
        )

print("\n" + "=" * 75)
print("STATISTICAL VALIDATION FILES SAVED")
print(OUTPUT_JSON.resolve())
print(OUTPUT_CSV.resolve())
print("Original reconciliation data preserved.")
