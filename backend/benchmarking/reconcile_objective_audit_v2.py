import csv
import json
from pathlib import Path
from collections import defaultdict

BASE = Path("backend/results/evaluations_v3_1_full")

MASTER = BASE / "objective_reconciliation_306.csv"
AUDIT = BASE / "phase2_unflagged_audit_review_complete.csv"

OUTPUT = BASE / "objective_reconciliation_306_v2.csv"
SUMMARY = BASE / "objective_reconciliation_v2_summary.json"
MODEL_SUMMARY = BASE / "objective_reconciliation_v2_model_summary.csv"

def load_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames)

master, master_fields = load_csv(MASTER)
audit, audit_fields = load_csv(AUDIT)

if len(master) != 306:
    raise ValueError(f"Expected 306 master records, got {len(master)}")

if len(audit) != 45:
    raise ValueError(f"Expected 45 audit records, got {len(audit)}")

key_fields = ["model", "question_id", "repetition"]

def key(row):
    return tuple(str(row[k]) for k in key_fields)

master_map = {key(r): r for r in master}

if len(master_map) != len(master):
    raise ValueError("Duplicate keys in master reconciliation.")

audit_keys = [key(r) for r in audit]

if len(set(audit_keys)) != len(audit_keys):
    raise ValueError("Duplicate keys in human audit.")

required = [
    "reviewer_decision",
    "verified_score",
    "reviewer_notes",
    "evaluation_type"
]

for field in required:
    if field not in audit_fields:
        raise ValueError(f"Missing audit field: {field}")

updated = 0

for reviewed in audit:
    k = key(reviewed)

    if k not in master_map:
        raise ValueError(f"Audit record not found in master: {k}")

    target = master_map[k]

    if target["review_source"] != "automated_unflagged":
        raise ValueError(f"Unexpected source for audit record: {k}")

    if reviewed["reviewer_decision"] != "correct":
        raise ValueError(f"Unexpected review decision: {k}")

    if float(reviewed["verified_score"]) != 100:
        raise ValueError(f"Unexpected verified score: {k}")

    if reviewed["evaluation_type"] != target["evaluation_type"]:
        raise ValueError(f"Evaluation type mismatch: {k}")

    target["final_correct"] = "True"
    target["final_score"] = "100.0"
    target["review_source"] = "human_sample_audit"
    target["review_file"] = AUDIT.name
    target["human_review_notes"] = reviewed["reviewer_notes"]

    updated += 1

if updated != 45:
    raise ValueError(f"Expected 45 updates, got {updated}")

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=master_fields)
    writer.writeheader()
    writer.writerows(master)

# Recalculate summary.
total = len(master)
correct = sum(str(r["final_correct"]).lower() == "true" for r in master)

human = [
    r for r in master
    if r["review_source"] in (
        "human_review",
        "human_sample_audit"
    )
]

automated = [
    r for r in master
    if r["review_source"] == "automated_unflagged"
]

by_model = defaultdict(lambda: {"total": 0, "correct": 0})
by_type = defaultdict(lambda: {"total": 0, "correct": 0})

for r in master:
    is_correct = str(r["final_correct"]).lower() == "true"

    for group, name in [
        (by_model, r["model"]),
        (by_type, r["evaluation_type"])
    ]:
        group[name]["total"] += 1
        group[name]["correct"] += int(is_correct)

model_rows = []

for model, values in sorted(by_model.items()):
    accuracy = 100 * values["correct"] / values["total"]
    model_rows.append({
        "model": model,
        "total": values["total"],
        "correct": values["correct"],
        "incorrect": values["total"] - values["correct"],
        "accuracy_percent": round(accuracy, 2)
    })

with MODEL_SUMMARY.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(model_rows[0].keys()))
    writer.writeheader()
    writer.writerows(model_rows)

summary = {
    "total_objective_responses": total,
    "correct": correct,
    "incorrect": total - correct,
    "hybrid_accuracy_percent": round(100 * correct / total, 2),
    "human_verified": len(human),
    "human_verified_correct": sum(
        str(r["final_correct"]).lower() == "true" for r in human
    ),
    "remaining_automated": len(automated),
    "new_human_sample_records": updated,
    "by_model": dict(by_model),
    "by_evaluation_type": dict(by_type)
}

SUMMARY.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 75)
print("OBJECTIVE RECONCILIATION V2")
print("=" * 75)
print("Total records:", total)
print("New human decisions merged:", updated)
print("Human verified:", len(human))
print("Remaining automated:", len(automated))
print("Correct:", correct)
print("Incorrect:", total - correct)
print("Hybrid accuracy:", summary["hybrid_accuracy_percent"], "%")

print("\nMODEL RESULTS:")
for r in model_rows:
    print(
        r["model"],
        f'{r["correct"]}/{r["total"]}',
        f'{r["accuracy_percent"]}%'
    )

print("\nSaved:")
print(OUTPUT.resolve())
print(SUMMARY.resolve())
print(MODEL_SUMMARY.resolve())
print("\nOriginal reconciliation preserved.")
