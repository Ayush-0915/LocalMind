import csv
import json
import random
from itertools import combinations
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")
SOURCE = BASE / "objective_reconciliation_306.csv"
OUTPUT = BASE / "phase2_paired_model_comparison.json"

ITERATIONS = 20000
SEED = 20261213

def parse_bool(value):
    return str(value).strip().lower() == "true"

def percentile(values, p):
    values = sorted(values)
    pos = (len(values) - 1) * p
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    fraction = pos - lo
    return values[lo] * (1 - fraction) + values[hi] * fraction

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

models = sorted({r["model"] for r in records})

# Structure: model -> question ID -> three repetition results.
data = {model: {} for model in models}

for r in records:
    data[r["model"]].setdefault(r["question_id"], []).append(
        parse_bool(r["final_correct"])
    )

question_sets = [set(data[m]) for m in models]

if not all(q == question_sets[0] for q in question_sets):
    raise ValueError("Models do not share identical question IDs.")

question_ids = sorted(question_sets[0])

if len(question_ids) != 34:
    raise ValueError(f"Expected 34 question clusters, got {len(question_ids)}")

for model in models:
    for qid in question_ids:
        if len(data[model][qid]) != 3:
            raise ValueError(f"Invalid repetition count: {model}, {qid}")

rng = random.Random(SEED)
results = []

for model_a, model_b in combinations(models, 2):

    observed_a = sum(
        sum(data[model_a][qid]) for qid in question_ids
    )
    observed_b = sum(
        sum(data[model_b][qid]) for qid in question_ids
    )

    observed_difference = (
        (observed_a - observed_b) / (len(question_ids) * 3)
    ) * 100

    bootstrap_differences = []

    for _ in range(ITERATIONS):
        sampled = rng.choices(
            question_ids,
            k=len(question_ids)
        )

        correct_a = sum(
            sum(data[model_a][qid]) for qid in sampled
        )
        correct_b = sum(
            sum(data[model_b][qid]) for qid in sampled
        )

        difference = (
            (correct_a - correct_b) / (len(sampled) * 3)
        ) * 100

        bootstrap_differences.append(difference)

    lower = percentile(bootstrap_differences, 0.025)
    upper = percentile(bootstrap_differences, 0.975)

    excludes_zero = lower > 0 or upper < 0

    results.append({
        "model_a": model_a,
        "model_b": model_b,
        "observed_accuracy_difference_pp": round(
            observed_difference, 2
        ),
        "ci_95_lower_pp": round(lower, 2),
        "ci_95_upper_pp": round(upper, 2),
        "ci_excludes_zero": excludes_zero,
        "bootstrap_iterations": ITERATIONS
    })

report = {
    "method": "paired question-cluster bootstrap",
    "question_clusters": len(question_ids),
    "repetitions_per_question": 3,
    "bootstrap_iterations": ITERATIONS,
    "random_seed": SEED,
    "comparisons": results,
    "limitations": [
        "Confidence intervals are exploratory and based on 34 question clusters.",
        "A confidence interval excluding zero is evidence of a paired difference, not proof of general superiority.",
        "Three pairwise comparisons require consideration of multiple-comparison error."
    ]
}

with OUTPUT.open("w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 70)
print("PHASE 2 — PAIRED MODEL COMPARISON")
print("=" * 70)

for r in results:
    print(f"\n{r['model_a']} vs {r['model_b']}")
    print(
        "Observed difference:",
        r["observed_accuracy_difference_pp"], "percentage points"
    )
    print(
        "95% paired bootstrap CI:",
        r["ci_95_lower_pp"], "to",
        r["ci_95_upper_pp"], "pp"
    )
    print(
        "CI excludes zero:",
        r["ci_excludes_zero"]
    )

print("\nSaved:", OUTPUT.resolve())
print("Original benchmark data preserved.")
