import json
import re
from typing import Any

OLLAMA_URL = "http://127.0.0.1:11434"
ROUTER_MODEL = "phi3:mini"

VALID_MODES = {"GENERAL", "PDF", "HYBRID"}


def classify_with_rules(question: str) -> str | None:
    """
    Apply conservative explicit-intent routing.

    HYBRID requires BOTH:
    1. An explicit reference to the user's documents.
    2. A request for additional explanation or examples.
    """

    q = question.lower().strip()

    document_patterns = [
        r"\bmy notes\b",
        r"\bfrom my notes\b",
        r"\bin my notes\b",
        r"\baccording to my notes\b",
        r"\bthe pdf\b",
        r"\bmy pdf\b",
        r"\bfrom the pdf\b",
        r"\bin the pdf\b",
        r"\baccording to the pdf\b",
        r"\bmy document\b",
        r"\bfrom my document\b",
        r"\bin my document\b",
        r"\buploaded files\b",
        r"\bmy files\b",
        r"\bnotes mein\b",
        r"\bnotes se\b",
        r"\bmeri notes\b",
        r"\bmere notes\b",
        r"\bpdf mein\b",
        r"\bpdf se\b",
        r"\bdocument se\b",
    ]

    has_document_intent = any(
        re.search(pattern, q) for pattern in document_patterns
    )

    # Without explicit document intent, rules must not select PDF or HYBRID.
    if not has_document_intent:
        return None

    additional_knowledge_patterns = [
        r"\breal[- ]world examples?\b",
        r"\bpractical examples?\b",
        r"\breal[- ]life examples?\b",
        r"\bgive .* examples?\b",
        r"\badd .* examples?\b",
        r"\bwith examples?\b",
        r"\bexample bhi\b",
        r"\bexamples? ke saath\b",
        r"\baur examples?\b",
        r"\bcompare .* with\b",
        r"\bcompare .* and\b",
        r"\bapplications?\b",
        r"\badvantages and disadvantages\b",
        r"\bpros and cons\b",
    ]

    wants_additional_knowledge = any(
        re.search(pattern, q)
        for pattern in additional_knowledge_patterns
    )

    if wants_additional_knowledge:
        return "HYBRID"

    return "PDF"


def build_router_prompt(question: str) -> str:
    return f"""
You are a strict intent classifier for LocalMind.

Choose exactly one mode:

GENERAL:
The user wants an answer using general pretrained knowledge.
Use GENERAL for educational explanations, examples, applications,
comparisons, coding questions, and factual questions when the user
does not explicitly ask to use their own documents.

PDF:
The user explicitly asks what their own notes, PDFs, uploaded
documents, or files contain. They want an answer grounded in those
documents only.

HYBRID:
The user explicitly asks to use their own notes, PDFs, uploaded
documents, or files AND also requests additional knowledge beyond
those documents, such as practical examples, applications,
comparisons, or supplementary explanations.

CRITICAL DECISION RULES:
1. A document reference is REQUIRED for PDF and HYBRID.
2. Asking for examples does NOT imply a document reference.
3. Asking for practical examples does NOT imply HYBRID.
4. Academic topics do NOT automatically imply document usage.
5. If no explicit document reference exists, ALWAYS choose GENERAL.
6. Never invent an intention to use notes or PDFs.
7. Understand Hindi and Hinglish by meaning.

EXAMPLES:
Question: "What is cloud computing?"
Mode: GENERAL

Question: "Explain sentiment lexicon with practical examples."
Mode: GENERAL

Question: "Explain sentiment lexicon from my notes."
Mode: PDF

Question: "Explain sentiment lexicon from my notes and give examples."
Mode: HYBRID

Question: "Mujhe machine learning samjhao."
Mode: GENERAL

Question: "Sentiment lexicon meri notes se samjhao."
Mode: PDF

Question: "Meri notes se sentiment lexicon samjhao aur examples bhi do."
Mode: HYBRID

Return only valid JSON:
{{"mode":"GENERAL","reason":"short explanation"}}

Allowed modes: GENERAL, PDF, HYBRID.

USER QUESTION:
{question}
""".strip()


def classify_question(question: str, api_post: Any) -> dict:
    """
    Classify a question using explicit-intent rules first,
    then local Ollama model inference.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    rule_mode = classify_with_rules(question)

    if rule_mode:
        return {
            "mode": rule_mode,
            "reason": "Explicit document or hybrid intent detected.",
            "method": "rules",
        }

    prompt = build_router_prompt(question)

    result = api_post(
        "/api/generate",
        {
            "model": ROUTER_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "5m",
            "format": "json",
            "options": {
                "temperature": 0,
                "num_predict": 100,
            },
        },
        timeout=120,
    )

    response = result.get("response", "").strip()

    try:
        parsed = json.loads(response)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Router returned invalid JSON: {response!r}"
        ) from exc

    mode = str(parsed.get("mode", "")).upper()

    if mode not in VALID_MODES:
        raise RuntimeError(
            f"Router returned invalid mode: {mode!r}"
        )

    return {
        "mode": mode,
        "reason": str(parsed.get("reason", "")),
        "method": "phi3",
    }


if __name__ == "__main__":
    print("LocalMind Knowledge Router module")
    print("Import classify_question() from localmind_rag.py")



