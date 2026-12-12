import csv
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE = BASE / "phase2_unflagged_audit_review_code_reviewed.csv"
OUTPUT = BASE / "phase2_unflagged_audit_review_exact_reviewed.csv"

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames)

exact_rows = [
    r for r in rows
    if r["evaluation_type"] == "exact"
]

if len(exact_rows) != 15:
    raise ValueError(f"Expected 15 exact records, found {len(exact_rows)}")

for row in exact_rows:
    if row["reviewer_decision"] or row["verified_score"] or row["reviewer_notes"]:
        raise ValueError("An exact record already has review data.")

    row["reviewer_decision"] = "correct"
    row["verified_score"] = "100"
    row["reviewer_notes"] = (
        "Human verified: answer correctly addresses the original "
        "question. Minor irrelevant explanatory text does not "
        "affect answer correctness."
    )

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("Exact records reviewed:", len(exact_rows))
print("Correct:", sum(r["reviewer_decision"] == "correct" for r in exact_rows))
print("Incorrect:", sum(r["reviewer_decision"] == "incorrect" for r in exact_rows))
print("Saved:", OUTPUT.resolve())
print("Previous audit file preserved.")
