import json
import csv
from pathlib import Path
from collections import Counter, defaultdict

root = Path("phase5/benchmark_data/actual_pdf_v1")
pool_file = Path("phase5/results/retrieval_pilot_v1/pooled_relevance_review.csv")
ranking_file = Path("phase5/results/retrieval_pilot_v1/retrieval_rankings.jsonl")
query_file = root / "evaluation_queries_v1.json"

queries = json.loads(query_file.read_text(encoding="utf-8"))["queries"]

with pool_file.open(encoding="utf-8-sig", newline="") as f:
    pool = list(csv.DictReader(f))

with ranking_file.open(encoding="utf-8") as f:
    rankings = [json.loads(line) for line in f if line.strip()]

approved = {
    q["query_id"]: {
        j["chunk_id"]: j["relevance"]
        for j in q["relevance_judgments"]
    }
    for q in queries
}

pool_ids = defaultdict(set)
pending = Counter()
approved_in_pool = Counter()
by_language = defaultdict(Counter)

for row in pool:
    qid = row["query_id"]
    pool_ids[qid].add(row["chunk_id"])

    if row["review_status"] == "pending_manual_review":
        pending[qid] += 1
        by_language[row["language"]]["pending"] += 1
    else:
        approved_in_pool[qid] += 1
        by_language[row["language"]]["approved"] += 1

missing_approved = {}
for qid, labels in approved.items():
    missing = set(labels) - pool_ids[qid]
    if missing:
        missing_approved[qid] = sorted(missing)

print("TOTAL POOLED PAIRS:", len(pool))
print("PENDING NEW JUDGMENTS:", sum(pending.values()))
print("ALREADY APPROVED IN POOL:", sum(approved_in_pool.values()))
print("ORIGINAL APPROVED JUDGMENTS:", sum(len(x) for x in approved.values()))
print("APPROVED JUDGMENTS MISSING FROM POOL:", sum(map(len, missing_approved.values())))

print("\n--- LANGUAGE BREAKDOWN ---")
for language, counts in sorted(by_language.items()):
    print(language, dict(counts))

print("\n--- QUERY BREAKDOWN ---")
for q in queries:
    qid = q["query_id"]
    print(
        qid,
        "|", q["language"],
        "| pooled:", len(pool_ids[qid]),
        "| pending:", pending[qid],
        "| approved in pool:", approved_in_pool[qid],
        "| approved missing:", len(missing_approved.get(qid, []))
    )

print("\n--- MISSING APPROVED JUDGMENTS ---")
for qid, ids in missing_approved.items():
    print(qid, ids)

print("\n--- TOP-1 RETRIEVAL COUNTS BY MODEL ---")
top1 = Counter(
    (r["model"], r["language"])
    for r in rankings if r["rank"] == 1
)
for key, count in sorted(top1.items()):
    print(key, count)

print("\nSTATUS: AUDIT COMPLETE")
