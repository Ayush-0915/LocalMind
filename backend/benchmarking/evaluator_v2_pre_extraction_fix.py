
from pathlib import Path

path = Path("backend/benchmarking/evaluator_v2.py")
source = path.read_text(encoding="utf-8-sig")

start = source.index("def extract_final_answer(")
end = source.index("# ---------------------------------------------------------\n# Numeric parsing", start)

replacement = r'''
EXPLANATION_MARKER = re.compile(
    r"(?i)(?:\*\*\s*reasoning\s*:\s*\*\*|\breasoning\s*:|"
    r"\*\*\s*explanation\s*:\s*\*\*|\bexplanation\s*:|"
    r"\bhere(?:'|’)s why\s*:?)"
)


def extract_final_answer(response: str) -> tuple[str, str]:
    """
    Prefer the answer-bearing section before explanatory content.
    Retain the full response if no explanation boundary is found.
    """
    response = str(response or "").strip()

    if not response:
        return "", "empty_response"

    boundary = EXPLANATION_MARKER.search(response)

    if boundary:
        answer_section = response[:boundary.start()].strip()
        extraction_method = "answer_before_explanation"
    else:
        answer_section = response
        extraction_method = "full_response_fallback"

    if not answer_section:
        answer_section = response

    # Prefer an explicit answer marker within the answer section.
    matches = list(ANSWER_MARKER.finditer(answer_section))

    if matches:
        match = matches[-1]
        candidate = answer_section[match.end():].strip()
        candidate = re.sub(r"^[\s:=-]+", "", candidate)
        candidate = first_sentence(candidate)
        return candidate.strip(" \t\r\n`'\""), "explicit_marker"

    # Otherwise, select the last sentence of the answer section.
    sentences = re.split(
        r"(?<=[.!?])\s+(?=[A-Z0-9])",
        answer_section
    )

    candidate = sentences[-1].strip() if sentences else answer_section

    # Remove conversational closings if they occur at the end.
    if re.match(
        r"(?i)^(let me know|feel free|if you have any)",
        candidate
    ):
        candidate = sentences[-2].strip() if len(sentences) > 1 else ""

    return candidate.strip(" \t\r\n`'\""), extraction_method


'''

source = source[:start] + replacement + source[end:]

# Normalize percentages during numeric extraction.
old = '''            else:
                values.append(float(token))'''

new = '''            else:
                number = float(token)

                # Convert percentages to their numeric equivalent.
                if match.end() < len(str(text)) and str(text)[match.end()] == "%":
                    number /= 100.0

                values.append(number)'''

if old not in source:
    raise SystemExit("Numeric extraction block not found. No patch saved.")

source = source.replace(old, new, 1)

path.write_text(source, encoding="utf-8")

print("Answer extraction updated.")
print("Explanation boundaries supported.")
print("Percentage normalization enabled.")
print("Evaluator patch saved:", path)
