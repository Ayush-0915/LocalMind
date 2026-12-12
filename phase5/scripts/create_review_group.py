import csv
import sys
from pathlib import Path

folder = Path("phase5/results/retrieval_pilot_v1")
source = folder / "pooled_relevance_review.csv"

if len(sys.argv) < 2:
    raise SystemExit(
        "Usage: python phase5/scripts/create_review_group.py en07 en08 ..."
    )

query_ids = list(dict.fromkeys(q.strip().lower() for q in sys.argv[1:]))

if not all(q for q in query_ids):
    raise SystemExit("Invalid empty query ID.")

if not source.exists():
    raise SystemExit(f"Source file not found: {source}")

with source.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

available_ids = {r["query_id"] for r in rows}
unknown_ids = [q for q in query_ids if q not in available_ids]

if unknown_ids:
    raise SystemExit(f"Unknown query IDs: {', '.join(unknown_ids)}")

selected = [
    r for r in rows
    if r["query_id"] in query_ids
    and r["review_status"] == "pending_manual_review"
]

selected.sort(
    key=lambda r: (
        query_ids.index(r["query_id"]),
        -len([x for x in r["retrieved_by"].split(";") if x]),
        int(r["best_rank"]),
        r["chunk_id"]
    )
)

if not selected:
    raise SystemExit("No pending passages found for these query IDs.")

fields = [
    "query_id", "language", "query", "chunk_id",
    "document", "page", "best_rank", "best_score",
    "retrieved_by", "chunk_text",
    "user_relevance", "review_notes"
]

filename = "review_group_" + "_".join(query_ids) + ".csv"
output = folder / filename

try:
    with output.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for r in selected:
            writer.writerow({
                **{k: r.get(k, "") for k in fields},
                "user_relevance": "",
                "review_notes": ""
            })
except FileExistsError:
    raise SystemExit(
        f"Output already exists: {output}\n"
        "Rename or move the existing file before generating again."
    )

print("Queries:", ", ".join(query_ids))
print("Pending passages:", len(selected))

for q in query_ids:
    count = sum(1 for r in selected if r["query_id"] == q)
    print(f"{q}: {count} passages")

print("Output:", output)
print("STATUS: PASS")
