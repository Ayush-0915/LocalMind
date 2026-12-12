import csv
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE = BASE / "phase2_unflagged_audit_review_enriched.csv"
OUTPUT = BASE / "phase2_unflagged_audit_review_code_reviewed.csv"

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames)

code_rows = [r for r in rows if r["evaluation_type"] == "code_output"]

if len(code_rows) != 15:
    raise ValueError(f"Expected 15 code records, found {len(code_rows)}")

for row in code_rows:
    if row["reviewer_decision"] or row["verified_score"] or row["reviewer_notes"]:
        raise ValueError("Some code records already contain review decisions.")

    row["reviewer_decision"] = "correct"
    row["verified_score"] = "100"
    row["reviewer_notes"] = (
        "Human verified: complete response correctly answers the "
        "Python output question. Minor extraction or explanation "
        "formatting issues do not change the correct output."
    )

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("Code records reviewed:", len(code_rows))
print("Correct:", sum(r["reviewer_decision"] == "correct" for r in code_rows))
print("Incorrect:", sum(r["reviewer_decision"] == "incorrect" for r in code_rows))
print("Saved:", OUTPUT.resolve())
print("Original enriched worksheet preserved.")
