import csv
import json
import random
import statistics
import re
from collections import defaultdict
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

OUTPUT_JSON = BASE / "phase2_academic_reasoning_stability.json"
OUTPUT_CSV = BASE / "phase2_academic_reasoning_repetition.csv"
QUESTION_CSV = BASE / "phase2_question_level_scores.csv"

SEED = 20261214
BOOTSTRAP_ITERATIONS = 10000

# Only completed individual AC and LR review files.
pattern = re.compile(r"^human_review_(AC\d\d|LR\d\d)\.csv$")

files = sorted(
    p for p in BASE.glob("human_review_*.csv")
    if pattern.match(p.name)
)

if len(files) != 16:
    raise ValueError(
        f"Expected 16 completed review files, found {len(files)}: "
        f"{[p.name for p in files]}"
    )

records = []

for path in files:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 9:
        raise ValueError(
            f"{path.name}: expected 9 responses, found {len(rows)}"
        )

    for r in rows:
        if not r.get("verified_score", "").strip():
            raise ValueError(
                f"Missing verified_score: {path.name}, "
                f"{r.get('model')}, {r.get('question_id')}"
            )

        score = float(r["verified_score"])

        if not 0 <= score <= 100:
            raise ValueError(f"Invalid score {score} in {path.name}")

        records.append({
            "model": r["model"],
            "question_id": r["question_id"],
            "domain": (
                "academic"
                if r["question_id"].startswith("AC")
                else "reasoning"
            ),
            "repetition": int(r["repetition"]),
            "verified_score": score,
            "review_file": path.name,
        })

expected_models = {"gemma2:9b", "phi3:mini", "mistral:7b"}

if {r["model"] for r in records} != expected_models:
    raise ValueError("Unexpected model distribution.")

if len(records) != 144:
    raise ValueError(f"Expected 144 completed records, got {len(records)}")

# Validate unique question/model/repetition combinations.
keys = [
    (r["model"], r["question_id"], r["repetition"])
    for r in records
]

if len(keys) != len(set(keys)):
    raise ValueError("Duplicate review records detected.")

by_group = defaultdict(list)
by_question = defaultdict(list)
by_repetition = defaultdict(list)

for r in records:
    by_group[(r["model"], r["domain"])].append(r)
    by_question[(r["model"], r["domain"], r["question_id"])].append(r)
    by_repetition[
        (r["model"], r["domain"], r["repetition"])
    ].append(r)

rng = random.Random(SEED)

def bootstrap_question_ci(question_means):
    values = list(question_means.values())

    samples = []

    for _ in range(BOOTSTRAP_ITERATIONS):
        chosen = rng.choices(values, k=len(values))
        samples.append(statistics.mean(chosen))

    samples.sort()

    return {
        "lower": round(samples[int(0.025 * BOOTSTRAP_ITERATIONS)], 2),
        "upper": round(samples[int(0.975 * BOOTSTRAP_ITERATIONS)], 2)
    }

summary = {
    "method": (
        "Human-verified scores; domain means use all question repetitions. "
        "Question-cluster bootstrap resamples questions."
    ),
    "completed_review_files": [p.name for p in files],
    "excluded_file": "human_review_AC08_AC10_pending.csv",
    "total_records": len(records),
    "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
    "random_seed": SEED,
    "models": {}
}

repetition_rows = []
question_rows = []

for model in sorted(expected_models):
    summary["models"][model] = {}

    for domain in ("academic", "reasoning"):
        subset = by_group[(model, domain)]

        expected_count = 30 if domain == "academic" else 18

        if len(subset) != expected_count:
            raise ValueError(
                f"{model}/{domain}: expected {expected_count}, "
                f"found {len(subset)}"
            )

        scores = [r["verified_score"] for r in subset]

        question_means = {}

        for qid in sorted({
            r["question_id"] for r in subset
        }):
            q_records = by_question[(model, domain, qid)]

            if len(q_records) != 3:
                raise ValueError(
                    f"{model}/{qid}: expected three repetitions."
                )

            q_mean = statistics.mean(
                r["verified_score"] for r in q_records
            )

            question_means[qid] = q_mean

            question_rows.append({
                "model": model,
                "domain": domain,
                "question_id": qid,
                "mean_verified_score": round(q_mean, 2),
                "minimum_score": min(
                    r["verified_score"] for r in q_records
                ),
                "maximum_score": max(
                    r["verified_score"] for r in q_records
                )
            })

        repetition_results = []

        for rep in (1, 2, 3):
            rep_records = by_repetition[(model, domain, rep)]

            rep_score = statistics.mean(
                r["verified_score"] for r in rep_records
            )

            repetition_results.append({
                "repetition": rep,
                "responses": len(rep_records),
                "mean_score": round(rep_score, 2)
            })

            repetition_rows.append({
                "model": model,
                "domain": domain,
                "repetition": rep,
                "responses": len(rep_records),
                "mean_score": round(rep_score, 2)
            })

        rep_means = [
            x["mean_score"] for x in repetition_results
        ]

        ci = bootstrap_question_ci(question_means)

        summary["models"][model][domain] = {
            "responses": len(subset),
            "questions": len(question_means),
            "overall_mean_score": round(
                statistics.mean(scores), 2
            ),
            "question_mean_score": round(
                statistics.mean(question_means.values()), 2
            ),
            "score_std_dev_across_all_responses": round(
                statistics.stdev(scores), 2
            ),
            "repetition_mean_score": round(
                statistics.mean(rep_means), 2
            ),
            "repetition_std_dev": round(
                statistics.stdev(rep_means), 2
            ),
            "minimum_question_score": round(
                min(question_means.values()), 2
            ),
            "maximum_question_score": round(
                max(question_means.values()), 2
            ),
            "question_cluster_bootstrap_95_ci": ci,
            "repetitions": repetition_results,
            "question_scores": question_means
        }

# Write the JSON report.
with OUTPUT_JSON.open("w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

# Write repetition CSV.
with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "model", "domain", "repetition",
            "responses", "mean_score"
        ]
    )
    writer.writeheader()
    writer.writerows(repetition_rows)

# Write question-level CSV.
with QUESTION_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "model", "domain", "question_id",
            "mean_verified_score",
            "minimum_score", "maximum_score"
        ]
    )
    writer.writeheader()
    writer.writerows(question_rows)

# Print results.
print("\n" + "=" * 75)
print("PHASE 2 — ACADEMIC AND REASONING STABILITY")
print("=" * 75)

print("Completed review files:", len(files))
print("Total verified responses:", len(records))
print("Pending file excluded: human_review_AC08_AC10_pending.csv")
print("Bootstrap iterations:", BOOTSTRAP_ITERATIONS)

for model, domains in summary["models"].items():
    print("\n" + "-" * 65)
    print(model)

    for domain, result in domains.items():
        print(f"\n{domain.upper()}")

        print(
            "Mean verified score:",
            result["overall_mean_score"], "/ 100"
        )

        print(
            "Question-level mean:",
            result["question_mean_score"], "/ 100"
        )

        print(
            "Repetition standard deviation:",
            result["repetition_std_dev"]
        )

        print(
            "Response standard deviation:",
            result["score_std_dev_across_all_responses"]
        )

        print(
            "Question-cluster 95% CI:",
            result["question_cluster_bootstrap_95_ci"]
        )

        print("Repetitions:")

        for rep in result["repetitions"]:
            print(
                f"  Rep {rep['repetition']}: "
                f"{rep['mean_score']}/100 "
                f"({rep['responses']} responses)"
            )

        print(
            "Question score range:",
            result["minimum_question_score"],
            "to",
            result["maximum_question_score"]
        )

print("\n" + "=" * 75)
print("STATISTICAL REPORTS SAVED")
print(OUTPUT_JSON.resolve())
print(OUTPUT_CSV.resolve())
print(QUESTION_CSV.resolve())
print("Original human-review files preserved.")
