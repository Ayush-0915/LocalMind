import csv
import json
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")
JSONL = Path("backend/results/multi_model/localmind_complete_450.jsonl")

SOURCE = BASE / "phase2_unflagged_audit_review.csv"
OUTPUT = BASE / "phase2_unflagged_audit_review_enriched.csv"

# Load original benchmark responses.
original = {}

with JSONL.open("r", encoding="utf-8") as f:
    for line_number, line in enumerate(f, 1):
        if not line.strip():
            continue

        record = json.loads(line)

        key = (
            record["model"],
            record["question_id"],
            str(record["repetition"])
        )

        if key in original:
            raise ValueError(f"Duplicate original JSONL key: {key}")

        original[key] = record

# Load selected human-review records.
with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames or [])

if len(rows) != 45:
    raise ValueError(f"Expected 45 audit records, found {len(rows)}")

# Add original source fields.
new_fields = [
    "original_question",
    "full_model_response",
    "original_success",
    "original_error",
    "original_timestamp"
]

for field in new_fields:
    if field not in fields:
        fields.append(field)

matched = 0
missing = []

for row in rows:
    key = (
        row["model"],
        row["question_id"],
        str(row["repetition"])
    )

    record = original.get(key)

    if record is None:
        missing.append(key)
        continue

    if record.get("reference_answer") != row["reference_answer"]:
        raise ValueError(f"Reference mismatch for {key}")

    row["original_question"] = record.get("question", "")
    row["full_model_response"] = record.get("response", "")
    row["original_success"] = record.get("success", "")
    row["original_error"] = record.get("error", "")
    row["original_timestamp"] = record.get("timestamp", "")

    matched += 1

if missing:
    raise ValueError(f"Missing original records: {missing}")

if matched != 45:
    raise ValueError(f"Expected 45 matches, got {matched}")

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("=" * 75)
print("ORIGINAL RESPONSE ENRICHMENT COMPLETE")
print("=" * 75)
print("Selected records:", len(rows))
print("Original records:", len(original))
print("Exact matches:", matched)
print("Missing matches:", len(missing))
print("Full questions included: YES")
print("Full model responses included: YES")
print("Reference answers validated: YES")
print("\nOUTPUT:", OUTPUT.resolve())
print("Previous worksheet preserved.")
