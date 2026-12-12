import json
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")

SOURCE = ROOT / "evaluation_queries_provisional_v1.json"
OUTPUT = ROOT / "evaluation_queries_v1.json"

data = json.loads(SOURCE.read_text(encoding="utf-8"))

assert len(data["queries"]) == 30

final_queries = []
grade_counts = {0: 0, 1: 0, 2: 0}

for query in data["queries"]:
    judgments = query["candidate_judgments"]

    approved_judgments = []

    for item in judgments:
        grade = item["relevance"]
        assert grade in (0, 1, 2)

        grade_counts[grade] += 1

        approved_judgments.append({
            "chunk_id": item["chunk_id"],
            "relevance": grade,
            "judgment_status": "user_approved",
            "rationale": item["rationale"]
        })

    final_queries.append({
        "query_id": query["query_id"],
        "language": query["language"],
        "query": query["query"],
        "relevance_judgments": approved_judgments,
        "review_status": "approved"
    })

final = {
    "dataset_name": "LocalMind Actual PDF Retrieval Evaluation",
    "version": "v1",
    "source": "ESI Unit-3 & 4 Notes.pdf",
    "total_queries": len(final_queries),
    "languages": {
        "English": 10,
        "Hindi": 10,
        "Hinglish": 10
    },
    "relevance_scale": {
        "2": "Relevant",
        "1": "Partial",
        "0": "Not relevant"
    },
    "ground_truth_status": "USER_APPROVED",
    "approval_basis": "User approved all provisional judgments.",
    "judgment_counts": {
        "relevant": grade_counts[2],
        "partial": grade_counts[1],
        "not_relevant": grade_counts[0]
    },
    "queries": final_queries
}

OUTPUT.write_text(
    json.dumps(final, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

# Re-open and validate the saved artifact.
saved = json.loads(OUTPUT.read_text(encoding="utf-8"))

assert saved["ground_truth_status"] == "USER_APPROVED"
assert len(saved["queries"]) == 30
assert sum(
    len(q["relevance_judgments"]) for q in saved["queries"]
) == 40
assert all(q["review_status"] == "approved" for q in saved["queries"])
assert all(
    j["judgment_status"] == "user_approved"
    for q in saved["queries"]
    for j in q["relevance_judgments"]
)

print("Queries:", len(saved["queries"]))
print("Judgments:", sum(len(q["relevance_judgments"]) for q in saved["queries"]))
print("Relevant:", grade_counts[2])
print("Partial:", grade_counts[1])
print("Not relevant:", grade_counts[0])
print("Ground truth:", saved["ground_truth_status"])
print("Output:", OUTPUT)
print("STATUS: PASS")
