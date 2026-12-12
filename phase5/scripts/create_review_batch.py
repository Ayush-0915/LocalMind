import csv
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: python create_review_batch.py <query_id>")

query_id = sys.argv[1]
folder = Path("phase5/results/retrieval_pilot_v1")
source = folder / "pooled_relevance_review.csv"
output = folder / f"review_batch_{query_id}.csv"

with source.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

batch = [
    row for row in rows
    if row["query_id"] == query_id
    and row["review_status"] == "pending_manual_review"
]

if not batch:
    raise SystemExit(f"No pending passages found for {query_id}")

batch.sort(
    key=lambda r: (
        -len(r["retrieved_by"].split(";")),
        int(r["best_rank"]),
        r["chunk_id"]
    )
)

fields = [
    "query_id", "query", "chunk_id", "document", "page",
    "best_rank", "best_score", "retrieved_by", "chunk_text",
    "user_relevance", "review_notes"
]

with output.open("x", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for row in batch:
        writer.writerow({
            **{key: row.get(key, "") for key in fields},
            "user_relevance": "",
            "review_notes": ""
        })

print("Query:", query_id)
print("Pending passages:", len(batch))
print("Output:", output)
print("STATUS: PASS")
