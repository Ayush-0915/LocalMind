import json
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")

DRAFT = ROOT / "evaluation_queries_draft.json"
CHUNKS = ROOT / "chunks/chunks.jsonl"
OUTPUT = ROOT / "evaluation_queries_provisional_v1.json"
REPORT = ROOT / "provisional_judgment_report.txt"

draft = json.loads(DRAFT.read_text(encoding="utf-8"))

chunk_map = {
    c["chunk_id"]: c
    for c in (
        json.loads(line)
        for line in CHUNKS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
}

# Query 7 concerns the components of aspect-based summarization.
# Its second candidate discusses data augmentation/traditional
# summarization, so it receives partial relevance.
PARTIAL_QUERY_INDEX = 7

queries = []
counts = {2: 0, 1: 0, 0: 0}

for query in draft["queries"]:
    qid = query["query_id"]
    index = int(qid[-2:])

    judgments = []

    for chunk_id in query["candidate_relevant_chunk_ids"]:
        if chunk_id not in chunk_map:
            raise ValueError(f"Unknown chunk ID: {chunk_id}")

        grade = 2
        rationale = "Passage directly supports answering the question."

        if index == PARTIAL_QUERY_INDEX and chunk_id == "5ca40459de1ed268":
            grade = 1
            rationale = (
                "Passage discusses dataset augmentation and traditional "
                "summarization, but does not directly explain all requested "
                "aspect-based summarization components."
            )

        judgments.append({
            "chunk_id": chunk_id,
            "relevance": grade,
            "judgment_status": "provisional_model_assisted",
            "rationale": rationale
        })

        counts[grade] += 1

    queries.append({
        "query_id": qid,
        "language": query["language"],
        "query": query["query"],
        "candidate_judgments": judgments,
        "review_status": "pending_user_approval"
    })

dataset = {
    "dataset_name": "LocalMind Actual PDF Retrieval Evaluation",
    "version": "provisional_v1",
    "source": "ESI Unit-3 & 4 Notes.pdf",
    "total_queries": len(queries),
    "relevance_scale": {
        "2": "Relevant",
        "1": "Partial",
        "0": "Not relevant"
    },
    "labeling_method": "Provisional model-assisted judgments from candidate passage text",
    "ground_truth_status": "NOT_VERIFIED_PENDING_USER_APPROVAL",
    "queries": queries
}

OUTPUT.write_text(
    json.dumps(dataset, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

with REPORT.open("w", encoding="utf-8") as f:
    f.write("LOCALMIND - PROVISIONAL RELEVANCE JUDGMENTS\n")
    f.write("=" * 80 + "\n")
    f.write("These labels are provisional and require user approval.\n\n")

    for q in queries:
        f.write(f"\n{q['query_id']} | {q['language']}\n")
        f.write(f"Question: {q['query']}\n")

        for j in q["candidate_judgments"]:
            f.write(
                f"  Grade {j['relevance']} | {j['chunk_id']} | "
                f"{j['rationale']}\n"
            )

print("Queries:", len(queries))
print("Judged candidate passages:", sum(counts.values()))
print("Relevant (2):", counts[2])
print("Partial (1):", counts[1])
print("Not relevant (0):", counts[0])
print("Pending approval:", len(queries))
print("JSON:", OUTPUT)
print("Review report:", REPORT)
print("STATUS: PASS - PROVISIONAL LABELS CREATED")
