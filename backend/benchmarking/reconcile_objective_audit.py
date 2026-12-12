from pathlib import Path
import csv
import json
from collections import defaultdict

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE_JSON = BASE / "20261212_135111_evaluations_v3_1.json"

REVIEW_FILES = [
    ("human_review_numeric_batch1.csv", "numeric"),
    ("human_review_numeric_batch2.csv", "numeric"),
    ("human_review_numeric_batch3.csv", "numeric"),
    ("human_review_code_output_15.csv", "code_output"),
    ("human_review_exact_1.csv", "exact"),
]

OBJECTIVE_TYPES = {"numeric", "code_output", "exact"}

def key(record):
    return (
        str(record["model"]),
        str(record["question_id"]),
        int(record["repetition"]),
        str(record["evaluation_type"]),
    )

def parse_bool(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return None

    value = str(value).strip().lower()

    if value in {"true", "1", "yes", "correct"}:
        return True
    if value in {"false", "0", "no", "incorrect"}:
        return False

    return None

def load_review(path, evaluation_type):
    reviews = {}

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        if row["evaluation_type"] != evaluation_type:
            raise ValueError(
                f"Wrong evaluation type in {path.name}: {row['evaluation_type']}"
            )

        if evaluation_type == "numeric":
            decision = parse_bool(row.get("verified_match"))

            if decision is None:
                decision = parse_bool(row.get("review_decision"))

            score_value = row.get("verified_score")
            notes = row.get("reviewer_notes", "")

        else:
            decision = parse_bool(row.get("human_verified_correct"))
            score_value = row.get("human_verified_score")
            notes = row.get("human_review_notes", "")

        if decision is None:
            raise ValueError(
                f"Missing/invalid human decision: {path.name}, "
                f"{row['question_id']}, {row['model']}, rep {row['repetition']}"
            )

        if score_value not in (None, ""):
            human_score = float(score_value)
            expected_score = 100.0 if decision else 0.0

            if human_score != expected_score:
                raise ValueError(
                    f"Unexpected human score {human_score} in {path.name}"
                )
        else:
            human_score = 100.0 if decision else 0.0

        k = key(row)

        if k in reviews:
            raise ValueError(f"Duplicate manual review key: {k}")

        reviews[k] = {
            "correct": decision,
            "score": human_score,
            "source": path.name,
            "notes": notes,
        }

    return reviews, len(rows)

# 1. Load the frozen original evaluations.
if not SOURCE_JSON.exists():
    raise FileNotFoundError(SOURCE_JSON)

with SOURCE_JSON.open("r", encoding="utf-8") as f:
    original_data = json.load(f)

if isinstance(original_data, list):
    original_records = original_data
elif isinstance(original_data, dict):
    original_records = original_data.get("evaluations", [])
else:
    raise ValueError("Unexpected original JSON structure.")

# 2. Load all five human-review files.
manual_reviews = {}
review_file_counts = {}

for filename, evaluation_type in REVIEW_FILES:
    path = BASE / filename

    if not path.exists():
        raise FileNotFoundError(path)

    loaded, count = load_review(path, evaluation_type)
    review_file_counts[filename] = count

    for k, value in loaded.items():
        if k in manual_reviews:
            raise ValueError(f"Duplicate review across files: {k}")
        manual_reviews[k] = value

if len(manual_reviews) != 87:
    raise ValueError(
        f"Expected 87 unique human reviews; found {len(manual_reviews)}"
    )

# 3. Select all objective records and validate original keys.
objective_records = [
    r for r in original_records
    if r.get("evaluation_type") in OBJECTIVE_TYPES
]

if len(objective_records) != 306:
    raise ValueError(
        f"Expected 306 objective records; found {len(objective_records)}"
    )

original_by_key = {}

for r in objective_records:
    k = key(r)

    if k in original_by_key:
        raise ValueError(f"Duplicate original evaluation key: {k}")

    original_by_key[k] = r

# Every human review must map to an original record.
unmatched_reviews = set(manual_reviews) - set(original_by_key)

if unmatched_reviews:
    raise ValueError(
        f"Manual reviews do not match original records: {unmatched_reviews}"
    )

# 4. Reconcile: human decisions override automated decisions.
reconciled = []

for k, original in original_by_key.items():
    review = manual_reviews.get(k)

    if review:
        final_correct = review["correct"]
        final_score = review["score"]
        review_source = "human_verified"
        review_file = review["source"]
        review_notes = review["notes"]
    else:
        automated = parse_bool(original.get("automated_match"))

        if automated is None:
            raise ValueError(
                f"Missing/invalid automated_match for unreviewed record: {k}"
            )

        final_correct = automated
        final_score = 100.0 if automated else 0.0
        review_source = "automated_unflagged"
        review_file = ""
        review_notes = ""

    reconciled.append({
        "model": original["model"],
        "question_id": original["question_id"],
        "category": original.get("category", ""),
        "evaluation_type": original["evaluation_type"],
        "repetition": int(original["repetition"]),
        "reference_answer": original.get("reference_answer", ""),
        "answer_candidate": original.get("answer_candidate", ""),
        "source_automated_match": original.get("automated_match"),
        "source_evaluation_score": original.get("score"),
        "final_correct": final_correct,
        "final_score": final_score,
        "review_source": review_source,
        "review_file": review_file,
        "human_review_notes": review_notes,
    })

# 5. Validate counts and model distribution.
assert len(reconciled) == 306
assert sum(r["review_source"] == "human_verified" for r in reconciled) == 87
assert sum(r["review_source"] == "automated_unflagged" for r in reconciled) == 219

models = sorted({r["model"] for r in reconciled})

for model in models:
    count = sum(r["model"] == model for r in reconciled)
    if count != 102:
        raise ValueError(f"{model}: expected 102 objective records, found {count}")

# 6. Aggregate results.
def aggregate(rows):
    total = len(rows)
    correct = sum(bool(r["final_correct"]) for r in rows)
    return {
        "responses": total,
        "correct": correct,
        "incorrect": total - correct,
        "accuracy_percent": round(100 * correct / total, 2) if total else None,
        "human_reviewed": sum(r["review_source"] == "human_verified" for r in rows),
        "automated_unflagged": sum(
            r["review_source"] == "automated_unflagged" for r in rows
        ),
    }

model_summary = {
    model: aggregate([r for r in reconciled if r["model"] == model])
    for model in models
}

type_summary = {
    evaluation_type: aggregate([
        r for r in reconciled
        if r["evaluation_type"] == evaluation_type
    ])
    for evaluation_type in sorted(OBJECTIVE_TYPES)
}

model_type_summary = {
    model: {
        evaluation_type: aggregate([
            r for r in reconciled
            if r["model"] == model
            and r["evaluation_type"] == evaluation_type
        ])
        for evaluation_type in sorted(OBJECTIVE_TYPES)
    }
    for model in models
}

repetition_summary = {
    model: {
        str(rep): aggregate([
            r for r in reconciled
            if r["model"] == model and r["repetition"] == rep
        ])
        for rep in (1, 2, 3)
    }
    for model in models
}

overall_summary = aggregate(reconciled)

# 7. Save separate outputs. Original V3.1 files remain untouched.
detail_path = BASE / "objective_reconciliation_306.csv"
summary_json_path = BASE / "objective_reconciliation_summary.json"
summary_csv_path = BASE / "objective_reconciliation_model_summary.csv"

with detail_path.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(reconciled[0].keys()))
    writer.writeheader()
    writer.writerows(reconciled)

summary = {
    "source_evaluation_file": SOURCE_JSON.name,
    "method": (
        "Human-reviewed decisions override automated decisions for reviewed "
        "records. Original automated_match is retained for unflagged objective records."
    ),
    "objective_record_count": len(reconciled),
    "human_reviewed_count": 87,
    "automated_unflagged_count": 219,
    "manual_review_files": review_file_counts,
    "overall": overall_summary,
    "by_model": model_summary,
    "by_evaluation_type": type_summary,
    "by_model_and_evaluation_type": model_type_summary,
    "by_model_and_repetition": repetition_summary,
    "limitations": [
        "The 219 unflagged records retain automated decisions and have not been individually human-verified.",
        "The resulting accuracy is a reconciled benchmark estimate, not a fully human-verified accuracy score.",
        "The 87 manually reviewed records were selected by the original evaluator's review flags."
    ]
}

with summary_json_path.open("w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

with summary_csv_path.open("w", encoding="utf-8-sig", newline="") as f:
    fields = [
        "model", "responses", "correct", "incorrect",
        "accuracy_percent", "human_reviewed", "automated_unflagged"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for model, metrics in model_summary.items():
        writer.writerow({"model": model, **metrics})

# 8. Print verification and leaderboard.
print("\n" + "=" * 72)
print("OBJECTIVE RECONCILIATION COMPLETED")
print("=" * 72)

print("Original evaluations:", len(original_records))
print("Objective records:", len(reconciled))
print("Human-reviewed:", overall_summary["human_reviewed"])
print("Automated unflagged:", overall_summary["automated_unflagged"])
print("Overall correct:", overall_summary["correct"])
print("Overall accuracy:", overall_summary["accuracy_percent"], "%")

print("\nMODEL LEADERBOARD")
for model, metrics in sorted(
    model_summary.items(),
    key=lambda item: item[1]["accuracy_percent"],
    reverse=True
):
    print(
        f"{model:15} "
        f"{metrics['correct']:3}/{metrics['responses']} "
        f"{metrics['accuracy_percent']:6.2f}% "
        f"(human reviewed: {metrics['human_reviewed']})"
    )

print("\nBY EVALUATION TYPE")
for evaluation_type, metrics in type_summary.items():
    print(
        f"{evaluation_type:12} "
        f"{metrics['correct']:3}/{metrics['responses']} "
        f"{metrics['accuracy_percent']:6.2f}%"
    )

print("\nMODEL × EVALUATION TYPE")
for model in models:
    print(f"\n{model}")
    for evaluation_type, metrics in model_type_summary[model].items():
        print(
            f"  {evaluation_type:12} "
            f"{metrics['correct']:2}/{metrics['responses']} "
            f"{metrics['accuracy_percent']:6.2f}%"
        )

print("\nSAVED FILES")
print(detail_path.resolve())
print(summary_json_path.resolve())
print(summary_csv_path.resolve())
print("\nOriginal V3.1 evaluation file preserved.")
