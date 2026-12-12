import csv
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE = BASE / "phase2_unflagged_audit_sample.csv"
OUTPUT = BASE / "phase2_unflagged_audit_review.csv"

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames or [])

required = [
    "model",
    "question_id",
    "repetition",
    "evaluation_type",
    "answer_candidate",
    "reference_answer",
    "review_source"
]

missing = [field for field in required if field not in fields]

if missing:
    raise ValueError(f"Missing required fields: {missing}")

if len(rows) != 45:
    raise ValueError(f"Expected 45 records, found {len(rows)}")

if any(r["review_source"] != "automated_unflagged" for r in rows):
    raise ValueError("Unexpected review source in sample.")

keys = [
    (r["model"], r["question_id"], r["repetition"])
    for r in rows
]

if len(keys) != len(set(keys)):
    raise ValueError("Duplicate records detected.")

review_fields = [
    "reviewer_decision",
    "verified_score",
    "reviewer_notes"
]

for field in review_fields:
    if field not in fields:
        fields.append(field)

for row in rows:
    for field in review_fields:
        row[field] = ""

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("=" * 70)
print("HUMAN REVIEW WORKSHEET CREATED")
print("=" * 70)
print("Records:", len(rows))
print("Unique records:", len(set(keys)))
print("Models:", len(set(r["model"] for r in rows)))
print("Categories:", len(set(r["evaluation_type"] for r in rows)))
print("Answer field: answer_candidate")
print("Reference field: reference_answer")

print("\nReview columns:")
for field in review_fields:
    print(" -", field)

print("\nSaved:", OUTPUT.resolve())
print("Source files preserved.")
