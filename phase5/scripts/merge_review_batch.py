import csv
import shutil
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit(
        "Usage: python merge_review_batch.py <approved_csv_filename>"
    )

folder = Path("phase5/results/retrieval_pilot_v1")
review_file = folder / sys.argv[1]
pool_file = folder / "pooled_relevance_review.csv"

if not review_file.exists():
    raise FileNotFoundError(f"Review file not found: {review_file}")

if not pool_file.exists():
    raise FileNotFoundError(f"Master pool not found: {pool_file}")

with review_file.open(encoding="utf-8-sig", newline="") as f:
    reviews = list(csv.DictReader(f))

if not reviews:
    raise ValueError("Review file is empty")

query_ids = sorted({r["query_id"] for r in reviews})
if not all(query_ids):
    raise ValueError("Missing query ID")

seen = set()
for r in reviews:
    key = (r["query_id"], r["chunk_id"])
    if key in seen:
        raise ValueError(f"Duplicate review: {key}")
    seen.add(key)

    if r["user_relevance"] not in {"0", "1", "2"}:
        raise ValueError(f"Invalid grade: {key}")

with pool_file.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    fields = list(reader.fieldnames)
    pool = list(reader)

lookup = {(r["query_id"], r["chunk_id"]): r for r in pool}

if len(lookup) != len(pool):
    raise ValueError("Duplicate query-chunk pairs in master pool")

for r in reviews:
    key = (r["query_id"], r["chunk_id"])

    if key not in lookup:
        raise ValueError(f"Passage missing from master pool: {key}")

    if lookup[key]["review_status"] != "pending_manual_review":
        raise ValueError(f"Passage is not pending: {key}")

for field in ["review_notes", "judgment_status", "approved_by"]:
    if field not in fields:
        fields.append(field)

# Make a unique backup for this group.
group_name = "_".join(query_ids)
backup = folder / f"pooled_relevance_review.pre_{group_name}_backup.csv"

if backup.exists():
    raise FileExistsError(f"Backup already exists: {backup}")

shutil.copy2(pool_file, backup)

for r in reviews:
    row = lookup[(r["query_id"], r["chunk_id"])]
    row["approved_relevance"] = r["user_relevance"]
    row["review_status"] = "approved_user"
    row["review_notes"] = r.get("review_notes", "")
    row["judgment_status"] = "user_approved"
    row["approved_by"] = "user"

temporary = folder / "pooled_relevance_review.tmp.csv"

try:
    with temporary.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(pool)

    temporary.replace(pool_file)

except Exception:
    if temporary.exists():
        temporary.unlink()
    raise

from collections import Counter, defaultdict

counts = defaultdict(Counter)
for r in reviews:
    counts[r["query_id"]][int(r["user_relevance"])] += 1

print("Queries:", ", ".join(query_ids))
print("Total judgments merged:", len(reviews))

for qid in query_ids:
    print(
        qid,
        "| Relevant:", counts[qid][2],
        "| Partial:", counts[qid][1],
        "| Not relevant:", counts[qid][0]
    )

print("Combined relevant:", sum(c[2] for c in counts.values()))
print("Combined partial:", sum(c[1] for c in counts.values()))
print("Combined not relevant:", sum(c[0] for c in counts.values()))
print("Backup:", backup)
print("Updated pool:", pool_file)
print("STATUS: PASS")

