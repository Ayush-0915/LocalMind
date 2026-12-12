import json
import math
import time
import urllib.request
import urllib.error
from pathlib import Path
try:
    from .knowledge_router import classify_question
except ImportError:
    from knowledge_router import classify_question


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORPUS = PROJECT_ROOT / "phase5" / "benchmark_data" / "actual_pdf_v1"

CHUNKS_FILE = CORPUS / "chunks" / "chunks.jsonl"
EMBEDDINGS_FILE = (
    CORPUS / "embeddings" / "embeddinggemma" / "embeddings.jsonl"
)

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "embeddinggemma:latest"
GEN_MODEL = "phi3:mini"

TOP_K = 5
EMBED_DIMENSIONS = 768


def read_jsonl(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    records = []
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid JSON in {path}, line {line_number}"
                    ) from exc

    return records


def api_post(endpoint, payload, timeout=300):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL + endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama HTTP {exc.code}: {details}"
        ) from exc

    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Cannot connect to Ollama. Check that Ollama is running."
        ) from exc


def cosine_similarity(a, b):
    if len(a) != len(b):
        raise ValueError("Embedding dimensions do not match")

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Zero-norm embedding detected")

    return dot / (norm_a * norm_b)


def load_corpus():
    print("\nLoading LocalMind corpus...")

    chunks = read_jsonl(CHUNKS_FILE)
    embeddings = read_jsonl(EMBEDDINGS_FILE)

    if not chunks:
        raise ValueError("No document chunks found")

    chunk_by_id = {item["chunk_id"]: item for item in chunks}
    embedding_by_id = {
        item["chunk_id"]: item for item in embeddings
    }

    if len(chunk_by_id) != len(chunks):
        raise ValueError("Duplicate chunk IDs detected")

    if len(embedding_by_id) != len(embeddings):
        raise ValueError("Duplicate embedding IDs detected")

    if set(chunk_by_id) != set(embedding_by_id):
        raise ValueError("Chunk and embedding IDs do not match")

    records = []

    for chunk_id, chunk in chunk_by_id.items():
        embedding_record = embedding_by_id[chunk_id]
        vector = embedding_record["embedding"]

        if len(vector) != EMBED_DIMENSIONS:
            raise ValueError(
                f"Invalid dimensions for {chunk_id}: {len(vector)}"
            )

        if not all(
            isinstance(value, (int, float)) and math.isfinite(value)
            for value in vector
        ):
            raise ValueError(f"Invalid vector values: {chunk_id}")

        if (
            embedding_record.get("model")
            != EMBED_MODEL
        ):
            raise ValueError(
                f"Unexpected embedding model for {chunk_id}"
            )

        if (
            chunk["document"] != embedding_record["document"]
            or chunk["page"] != embedding_record["page"]
        ):
            raise ValueError(
                f"Document metadata mismatch: {chunk_id}"
            )

        records.append({
            "chunk_id": chunk_id,
            "document": chunk["document"],
            "page": chunk["page"],
            "text": chunk["text"],
            "embedding": vector
        })

    print(f"Loaded chunks: {len(records)}")
    print(f"Embedding dimensions: {EMBED_DIMENSIONS}")
    print("Corpus validation: PASS")

    return records


def embed_query(question):
    formatted_query = "task: search result | query: " + question

    result = api_post(
        "/api/embed",
        {
            "model": EMBED_MODEL,
            "input": formatted_query,
            "truncate": False,
            "keep_alive": "5m"
        }
    )

    vectors = result.get("embeddings", [])

    if len(vectors) != 1:
        raise RuntimeError("Unexpected query embedding response")

    vector = vectors[0]

    if len(vector) != EMBED_DIMENSIONS:
        raise ValueError("Query embedding dimension mismatch")

    if not all(math.isfinite(value) for value in vector):
        raise ValueError("Invalid query embedding values")

    return vector


def retrieve(question, records):
    query_vector = embed_query(question)

    ranked = []

    for record in records:
        score = cosine_similarity(
            query_vector,
            record["embedding"]
        )

        ranked.append((score, record))

    ranked.sort(key=lambda item: item[0], reverse=True)

    return ranked[:TOP_K]


def build_prompt(question, retrieved):
    context_parts = []

    for index, (score, record) in enumerate(retrieved, 1):
        source_id = f"S{index}"

        context_parts.append(
            f"[{source_id}]\n"
            f"Document: {record['document']}\n"
            f"Page: {record['page']}\n"
            f"Passage:\n{record['text']}"
        )

    context = "\n\n".join(context_parts)

    return f"""
You are LocalMind, a local academic study assistant.

Answer the user's question using ONLY the supplied document passages.

STRICT RULES:
1. Do not invent facts or add unsupported information.
2. If the passages do not contain sufficient evidence, clearly say:
   "The available document passages do not provide enough information
   to answer this question."
3. Cite factual claims using source IDs such as [S1] or [S2].
4. Use only source IDs provided in the context.
5. Answer in the same language as the user's question:
   English, Hindi, or Hinglish.
6. Explain clearly and directly.
7. Do not claim that you have read material outside the supplied passages.

DOCUMENT CONTEXT:

{context}

USER QUESTION:

{question}

GROUNDED ANSWER:
""".strip()


def build_general_prompt(question):
    return f"""
You are LocalMind, a helpful academic AI assistant.

Answer the user's question using your general pretrained knowledge.

RULES:
1. Do not use or refer to the user's PDFs or uploaded documents.
2. Do not invent document citations or source IDs.
3. Explain concepts accurately and clearly.
4. Answer in the same language as the user: English, Hindi, or Hinglish.
5. If uncertain, clearly communicate uncertainty.
6. Use examples when they help explain the concept.

USER QUESTION:
{question}

GENERAL KNOWLEDGE ANSWER:
""".strip()


def build_hybrid_prompt(question, retrieved):
    context_parts = []

    for index, (score, record) in enumerate(retrieved, 1):
        source_id = f"S{index}"

        context_parts.append(
            f"[{source_id}]\\n"
            f"Document: {record['document']}\\n"
            f"Page: {record['page']}\\n"
            f"Passage:\\n{record['text']}"
        )

    context = "\\n\\n".join(context_parts)

    return f"""
You are LocalMind, an academic assistant with two distinct knowledge sources.

Answer the user's question in TWO SEPARATE SECTIONS.

SECTION 1: FROM YOUR DOCUMENTS
- Use ONLY the supplied document passages.
- Cite factual claims using the supplied source IDs, such as [S1].
- Never invent citations.
- If the passages are insufficient, explicitly say so.
- Do not fill missing document information using pretrained knowledge.

SECTION 2: ADDITIONAL EXPLANATION
- Supplement the topic using your general pretrained knowledge.
- Provide useful examples, applications, or comparisons as requested.
- Do NOT cite document source IDs in this section.
- Do NOT imply that general knowledge came from the user's documents.
- Clearly distinguish supplementary information from document evidence.

LANGUAGE:
Answer in the same language as the user's question: English, Hindi, or Hinglish.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
""".strip()


def generate_answer(prompt):
    result = api_post(
        "/api/generate",
        {
            "model": GEN_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0.2,
                "num_predict": 300
            }
        },
        timeout=300
    )

    answer = result.get("response", "").strip()

    if not answer:
        raise RuntimeError("Phi-3 returned an empty answer")

    return answer, result


def ask_question(question, records):
    print("\\n" + "=" * 70)
    print("QUESTION:", question)
    print("=" * 70)

    start = time.perf_counter()

    print("\\nClassifying knowledge intent...")

    routing = classify_question(question, api_post)
    mode = routing["mode"]

    print(f"Knowledge mode: {mode}")
    print(f"Router method: {routing['method']}")
    print(f"Router reason: {routing['reason']}")

    retrieved = []
    generation_stats = {}

    if mode == "GENERAL":
        print("\\nUsing general pretrained knowledge.")
        prompt = build_general_prompt(question)

    elif mode == "PDF":
        print("\\nRetrieving document passages...")
        retrieved = retrieve(question, records)
        prompt = build_prompt(question, retrieved)

    elif mode == "HYBRID":
        print("\\nRetrieving document passages for hybrid answer...")
        retrieved = retrieve(question, records)
        prompt = build_hybrid_prompt(question, retrieved)

    else:
        raise RuntimeError(f"Unsupported knowledge mode: {mode}")

    if retrieved:
        print("\\nTOP RETRIEVED SOURCES")

        for index, (score, record) in enumerate(retrieved, 1):
            print(
                f"\\n[S{index}] {record['document']} | "
                f"Page {record['page']} | "
                f"Similarity: {score:.4f}"
            )
            print(
                record["text"][:350].replace("\\n", " ") + "..."
            )

    print("\\nGenerating answer with Phi-3 Mini...")

    answer, generation_stats = generate_answer(prompt)

    elapsed = time.perf_counter() - start

    print("\\n" + "=" * 70)
    print(f"LOCALMIND ANSWER — {mode}")
    print("=" * 70)
    print(answer)

    if retrieved:
        print("\\n" + "=" * 70)
        print("DOCUMENT SOURCE REFERENCES")

        for index, (_, record) in enumerate(retrieved, 1):
            print(
                f"[S{index}] {record['document']} "
                f"- Page {record['page']}"
            )

    print("\\nPERFORMANCE")
    print(f"Total question time: {elapsed:.2f} seconds")
    print(
        "Generation tokens:",
        generation_stats.get("eval_count", "N/A")
    )

    duration_ns = generation_stats.get("eval_duration")

    if duration_ns:
        token_count = generation_stats.get("eval_count", 0)
        print(
            f"Generation speed: "
            f"{token_count / (duration_ns / 1e9):.2f} tokens/sec"
        )


def main():
    print("=" * 70)
    print("LOCALMIND - LOCAL ACADEMIC AI ASSISTANT")
    print("=" * 70)
    print(f"Embedding model: {EMBED_MODEL}")
    print(f"Generation model: {GEN_MODEL}")
    print(f"Top-K retrieval: {TOP_K}")
    print("Operation: Local Ollama API")

    records = load_corpus()

    print("\nLocalMind is ready!")
    print("Type a question or type 'exit' to quit.")

    while True:
        try:
            question = input("\nYou: ").strip()

            if question.lower() in {"exit", "quit"}:
                print("\nLocalMind session ended.")
                break

            if not question:
                continue

            ask_question(question, records)

        except KeyboardInterrupt:
            print("\n\nLocalMind session ended.")
            break

        except Exception as exc:
            print(f"\nERROR: {exc}")


if __name__ == "__main__":
    main()


