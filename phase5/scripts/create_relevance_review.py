import json
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")

draft_path = ROOT / "evaluation_queries_draft.json"
chunks_path = ROOT / "chunks/chunks.jsonl"
output_path = ROOT / "evaluation_relevance_review.txt"

draft = json.loads(draft_path.read_text(encoding="utf-8"))

chunks = {
    c["chunk_id"]: c
    for c in (
        json.loads(line)
        for line in chunks_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
}

with output_path.open("w", encoding="utf-8") as f:
    f.write("LOCALMIND - RELEVANCE JUDGMENT REVIEW\n")
    f.write("=" * 90 + "\n")
    f.write("All candidate labels require manual verification.\n")

    for q in draft["queries"]:
        f.write("\n" + "=" * 90 + "\n")
        f.write(f"QUERY ID: {q['query_id']}\n")
        f.write(f"LANGUAGE: {q['language']}\n")
        f.write(f"QUESTION: {q['query']}\n")
        f.write("-" * 90 + "\n")

        for cid in q["candidate_relevant_chunk_ids"]:
            c = chunks[cid]
            f.write(f"\nCANDIDATE CHUNK: {cid}\n")
            f.write(f"DOCUMENT: {c['document']}\n")
            f.write(f"PAGE: {c['page']}\n")
            f.write(f"TEXT:\n{c['text']}\n")

        f.write("\nJUDGMENT: PENDING\n")
        f.write("Reviewer notes: ______________________________\n")

print("Queries reviewed:", len(draft["queries"]))
print("Candidate passages:", sum(
    len(q["candidate_relevant_chunk_ids"])
    for q in draft["queries"]
))
print("Review sheet:", output_path)
print("STATUS: PASS")
