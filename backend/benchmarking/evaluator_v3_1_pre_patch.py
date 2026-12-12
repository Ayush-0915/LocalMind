from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_INPUT = Path(
    "backend/results/multi_model/20261212_060630_d8864e_results.jsonl"
)
DEFAULT_DATASET = Path("backend/datasets/academic_benchmark_v2.json")
DEFAULT_ACADEMIC_RUBRICS = Path("backend/datasets/rubrics_v2.json")
DEFAULT_REASONING_RUBRICS = Path(
    "backend/datasets/reasoning_rubrics_v2.json"
)
DEFAULT_OUTPUT_DIR = Path("backend/results/evaluations_v3_1")


# ---------------------------------------------------------
# Text normalization and conservative answer extraction
# ---------------------------------------------------------

def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


def contains_phrase(text: str, phrase: str) -> bool:
    """
    Match a phrase in text.
    Short phrases use word boundaries to avoid matching
    values such as 3 inside 13.
    """
    phrase = str(phrase).strip()
    if not phrase:
        return False

    if len(phrase) <= 2:
        return bool(
            re.search(
                rf"(?<![a-zA-Z0-9]){re.escape(phrase)}(?![a-zA-Z0-9])",
                text,
                re.IGNORECASE,
            )
        )

    return normalize_text(phrase) in normalize_text(text)


ANSWER_MARKER = re.compile(
    r"(?:final\s+answer|correct\s+answer|answer|output|result)"
    r"\s*(?:(?:is)\s*|[:=]\s*)",
    re.IGNORECASE,
)


def first_sentence(text: str) -> str:
    text = text.strip()
    parts = re.split(
        r"(?<=[.!?])\s+(?=[A-Z0-9])",
        text,
        maxsplit=1,
    )
    return parts[0].strip() if parts else text


EXPLANATION_MARKER = re.compile(
    '^[ \\t]*[*]{0,2}(reasoning|explanation):?[*]{0,2}[ \\t]*$',
    re.IGNORECASE | re.MULTILINE,
)


def extract_final_answer(response: str) -> tuple[str, str]:
    """
    Extract a proposed answer without allowing later explanations
    to override it accidentally.

    Extraction priority:
    1. Explicit answer marker within the answer section.
    2. Explicit conclusion sentence.
    3. Short initial answer.
    4. First sentence as a conservative fallback.

    This function does not determine whether the answer is correct.
    """

    response = str(response or "").strip()

    if not response:
        return "", "empty_response"

    # Separate the answer from subsequent reasoning/explanations.
    boundary = EXPLANATION_MARKER.search(response)

    if boundary:
        answer_section = response[:boundary.start()].strip()
        section_method = "answer_before_explanation"
    else:
        answer_section = response
        section_method = "full_response_fallback"

    if not answer_section:
        answer_section = response

    # Prefer explicit answer/output/result markers within this section.
    matches = list(ANSWER_MARKER.finditer(answer_section))

    if matches:
        match = matches[-1]
        candidate = answer_section[match.end():].strip()
        candidate = re.sub(r"^[\s:=-]+", "", candidate)
        candidate = first_sentence(candidate)

        if candidate:
            return candidate.strip(" \t\r\n`'\"*"), "explicit_marker"

    # Split the remaining answer section into sentences.
    sentences = [
        item.strip()
        for item in re.split(
            r"(?<=[.!?])\s+|\n+",
            answer_section
        )
        if item.strip()
    ]

    if not sentences:
        return "", "empty_response"

    # Prefer an explicit conclusion, but only before the explanation.
    conclusion_pattern = re.compile(
        r"(?i)^(?:therefore\b|thus\b|hence\b|"
        r"so[, ]|in conclusion\b|final answer\b)"
    )

    conclusions = [
        sentence for sentence in sentences
        if conclusion_pattern.search(
            sentence.strip(" \t\r\n`'\"*")
        )
    ]

    if conclusions:
        return (
            conclusions[-1].strip(" \t\r\n`'\"*"),
            "conclusion_sentence",
        )

    # A short opening statement is often the direct answer.
    first = sentences[0].strip(" \t\r\n`'\"*")
    word_count = len(re.findall(r"\b[\w'-]+\b", first))

    is_explanatory = bool(
        re.search(
            r"(?i)\b(formula|reasoning|calculation|because)\b|=",
            first
        )
    )

    if word_count <= 8 and not is_explanatory:
        return first, "short_initial_answer"

    # Conservative fallback: do not use a later explanatory sentence
    # as a substitute for the initial proposed answer.
    return first, "first_sentence_fallback"


# ---------------------------------------------------------
# Numeric parsing
# ---------------------------------------------------------

NUMBER_PATTERN = re.compile(
    r"(?<![\w.])"
    r"[-+]?\d+(?:\.\d+)?\s*/\s*[-+]?\d+(?:\.\d+)?"
    r"|"
    r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?![\w])"
)


def extract_numbers(text: str) -> list[float]:
    values = []

    source_text = str(text)

    for match in NUMBER_PATTERN.finditer(source_text):
        token = match.group(0).replace(" ", "")

        try:
            if "/" in token:
                numerator, denominator = token.split("/", 1)
                denominator_value = float(denominator)

                if denominator_value == 0:
                    continue

                values.append(float(numerator) / denominator_value)
            else:
                number = float(token)

                if match.end() < len(source_text) and source_text[match.end()] == "%":
                    number /= 100.0

                values.append(number)
        except ValueError:
            continue

    return values


# ---------------------------------------------------------
# Rubric evaluation
# ---------------------------------------------------------

def evaluate_rubric(
    response: str,
    rubric: dict,
) -> tuple[float, list[dict]]:
    total_points = sum(
        criterion["points"] for criterion in rubric["criteria"]
    )

    if total_points <= 0:
        raise ValueError("Rubric has no positive scoring points.")

    earned_points = 0
    criterion_results = []

    for criterion in rubric["criteria"]:
        matched_phrases = [
            phrase
            for phrase in criterion["accepted_phrases"]
            if contains_phrase(response, phrase)
        ]

        matched = bool(matched_phrases)

        if matched:
            earned_points += criterion["points"]

        criterion_results.append({
            "criterion": criterion["name"],
            "possible_points": criterion["points"],
            "earned_points": criterion["points"] if matched else 0,
            "matched": matched,
            "matched_phrases": matched_phrases,
        })

    score = round(earned_points / total_points * 100, 2)

    return score, criterion_results


# ---------------------------------------------------------
# Individual response evaluation
# ---------------------------------------------------------

def evaluate_record(
    record: dict,
    question: dict,
    rubric_map: dict,
) -> dict:

    evaluation_type = question["evaluation_type"]
    response = str(record.get("response") or "")
    success = bool(record.get("success")) and not record.get("error")

    candidate, extraction_method = extract_final_answer(response)

    result = {
        "model": record.get("model"),
        "question_id": record.get("question_id"),
        "category": record.get("category"),
        "repetition": record.get("repetition"),
        "evaluation_type": evaluation_type,
        "response": response,
        "reference_answer": question.get("reference_answer"),
        "answer_candidate": candidate,
        "answer_extraction_method": extraction_method,
        "score": None,
        "automated_match": None,
        "manual_review_required": False,
        "manual_review_reasons": [],
        "criterion_results": [],
        "error": record.get("error"),
        "metrics": record.get("metrics", {}),
        "timestamp": record.get("timestamp"),
    }

    if not success:
        result["manual_review_required"] = True
        result["manual_review_reasons"].append(
            "Inference failed or returned an error."
        )
        return result

    # Any fallback extraction is less reliable.
    if extraction_method != "explicit_marker":
        result["manual_review_required"] = True
        result["manual_review_reasons"].append(
            "No explicit final-answer marker was found."
        )

    # Exact answer evaluation.
    if evaluation_type == "exact":
        key_points = question.get("key_points", [])

        if not key_points:
            key_points = [question.get("reference_answer", "")]

        matched_points = [
            point for point in key_points
            if contains_phrase(candidate, point)
        ]

        matched = bool(matched_points)

        result["score"] = 100.0 if matched else 0.0
        result["automated_match"] = matched
        result["matched_key_points"] = matched_points

    # Numeric answer evaluation.
    elif evaluation_type == "numeric":
        expected = float(question["expected_value"])
        tolerance = float(question.get("tolerance", 0))
        values = extract_numbers(candidate)

        result["extracted_numeric_values"] = values
        result["expected_value"] = expected
        result["tolerance"] = tolerance

        if not values:
            matched = False
            result["manual_review_required"] = True
            result["manual_review_reasons"].append(
                "No numeric answer could be extracted."
            )
        else:
            # The last numeric value in the answer candidate is
            # treated as the proposed final result.
            proposed = values[-1]
            matched = abs(proposed - expected) <= tolerance

            if len(values) > 1:
                result["manual_review_required"] = True
                result["manual_review_reasons"].append(
                    "Multiple numeric values appear in the answer candidate."
                )

            result["proposed_numeric_answer"] = proposed

        result["score"] = 100.0 if matched else 0.0
        result["automated_match"] = matched

    # Programming output evaluation.
    elif evaluation_type == "code_output":
        expected = str(question["expected_output"]).strip()

        matched = contains_phrase(candidate, expected)

        result["expected_output"] = expected
        result["score"] = 100.0 if matched else 0.0
        result["automated_match"] = matched

    # Academic concept and reasoning rubric evaluation.
    elif evaluation_type in ("rubric", "reasoning"):
        rubric = rubric_map.get(question["id"])

        if rubric is None:
            raise ValueError(
                f"Missing rubric for question {question['id']}"
            )

        score, criteria = evaluate_rubric(response, rubric)

        result["score"] = score
        result["criterion_results"] = criteria

        # Phrase coverage is not a verified correctness judgment.
        result["manual_review_required"] = True
        result["manual_review_reasons"].append(
            "Weighted phrase matching requires human verification."
        )

        if rubric.get("manual_review"):
            result["manual_review_reasons"].append(
                rubric.get("review_reason", "Reasoning review required.")
            )

    else:
        raise ValueError(
            f"Unsupported evaluation type: {evaluation_type}"
        )

    return result


# ---------------------------------------------------------
# Summary generation
# ---------------------------------------------------------

def build_summary(evaluations: list[dict]) -> dict:
    groups = defaultdict(list)

    for item in evaluations:
        groups[(item["model"], item["evaluation_type"])].append(item)

    model_summaries = defaultdict(dict)
    csv_rows = []

    for (model, evaluation_type), items in sorted(groups.items()):
        valid_scores = [
            item["score"] for item in items
            if item["score"] is not None
        ]

        average_score = (
            round(sum(valid_scores) / len(valid_scores), 2)
            if valid_scores else None
        )

        automated_matches = [
            item for item in items
            if item["automated_match"] is not None
        ]

        match_count = sum(
            item["automated_match"] is True
            for item in automated_matches
        )

        manual_count = sum(
            item["manual_review_required"] for item in items
        )

        group_summary = {
            "evaluation_type": evaluation_type,
            "response_count": len(items),
            "scored_response_count": len(valid_scores),
            "average_automated_score": average_score,
            "objective_match_count": match_count,
            "objective_comparison_count": len(automated_matches),
            "manual_review_count": manual_count,
        }

        model_summaries[model][evaluation_type] = group_summary

        csv_rows.append({
            "model": model,
            **group_summary,
        })

    overall = {
        "total_responses": len(evaluations),
        "successful_evaluations": sum(
            item["score"] is not None for item in evaluations
        ),
        "manual_review_required": sum(
            item["manual_review_required"] for item in evaluations
        ),
        "failed_or_unscored": sum(
            item["score"] is None for item in evaluations
        ),
    }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "methodology": (
            "Deterministic phrase matching and conservative answer "
            "extraction. Scores are automated evaluation signals, "
            "not verified model accuracy."
        ),
        "overall": overall,
        "models": dict(model_summaries),
        "csv_rows": csv_rows,
    }


# ---------------------------------------------------------
# Built-in false-positive regression tests
# ---------------------------------------------------------

def run_self_tests():
    tests = [
        {
            "name": "Numeric: final answer overrides earlier number",
            "response": "The theoretical value is 100, but the final answer is 20.",
            "expected": 20,
        },
        {
            "name": "Numeric: wrong final answer is not rescued by explanation",
            "response": "The correct calculation is 512. Final answer: 256.",
            "expected": 256,
        },
        {
            "name": "Code: explicit output extraction",
            "response": "The output is 512. Exponentiation is right associative.",
            "expected": 512,
        },
    ]

    print("LOCALMIND EVALUATOR V3.1 SELF-TEST")
    print("=" * 50)

    failures = 0

    for test in tests:
        candidate, method = extract_final_answer(test["response"])
        values = extract_numbers(candidate)

        passed = bool(values) and values[-1] == test["expected"]

        print(
            f"{'PASS' if passed else 'FAIL'} | {test['name']} "
            f"| candidate={candidate!r} | method={method}"
        )

        if not passed:
            failures += 1

    # Explicitly verify that the wrong final result does not pass.
    candidate, _ = extract_final_answer(
        "The correct calculation is 512. Final answer: 256."
    )
    values = extract_numbers(candidate)

    false_positive_blocked = bool(values) and values[-1] != 512

    print(
        f"{'PASS' if false_positive_blocked else 'FAIL'} | "
        "False-positive guard"
    )

    if not false_positive_blocked:
        failures += 1

    print("-" * 50)
    print("Tests:", len(tests) + 1)
    print("Failures:", failures)

    return failures == 0


# ---------------------------------------------------------
# Main evaluation workflow
# ---------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="LocalMind Evaluation Engine V2"
    )

    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument(
        "--academic-rubrics",
        type=Path,
        default=DEFAULT_ACADEMIC_RUBRICS,
    )
    parser.add_argument(
        "--reasoning-rubrics",
        type=Path,
        default=DEFAULT_REASONING_RUBRICS,
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run answer-extraction regression tests only.",
    )

    args = parser.parse_args()

    if args.self_test:
        raise SystemExit(0 if run_self_tests() else 1)

    for path in [
        args.input,
        args.dataset,
        args.academic_rubrics,
        args.reasoning_rubrics,
    ]:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    academic = json.loads(
        args.academic_rubrics.read_text(encoding="utf-8")
    )
    reasoning = json.loads(
        args.reasoning_rubrics.read_text(encoding="utf-8")
    )

    question_map = {
        question["id"]: question
        for question in dataset["questions"]
    }

    rubric_map = {
        item["id"]: item
        for item in academic["questions"] + reasoning["questions"]
    }

    evaluations = []
    seen_records = set()

    with args.input.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            record = json.loads(line)
            question_id = record.get("question_id")

            if question_id not in question_map:
                raise ValueError(
                    f"Unknown question ID {question_id} "
                    f"on JSONL line {line_number}"
                )

            identity = (
                record.get("model"),
                question_id,
                record.get("repetition"),
            )

            if identity in seen_records:
                raise ValueError(
                    f"Duplicate benchmark record: {identity}"
                )

            seen_records.add(identity)

            question = question_map[question_id]

            evaluations.append(
                evaluate_record(record, question, rubric_map)
            )

    summary = build_summary(evaluations)

    args.output_dir.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    evaluation_path = (
        args.output_dir / f"{run_id}_evaluations_v3_1.json"
    )
    summary_path = (
        args.output_dir / f"{run_id}_summary_v3_1.json"
    )
    csv_path = (
        args.output_dir / f"{run_id}_summary_v3_1.csv"
    )

    evaluation_document = {
        "version": "3.1",
        "source_file": str(args.input),
        "dataset_file": str(args.dataset),
        "academic_rubrics_file": str(args.academic_rubrics),
        "reasoning_rubrics_file": str(args.reasoning_rubrics),
        "evaluation_count": len(evaluations),
        "evaluations": evaluations,
    }

    evaluation_path.write_text(
        json.dumps(evaluation_document, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    summary_path.write_text(
        json.dumps(summary, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    with csv_path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        fieldnames = [
            "model",
            "evaluation_type",
            "response_count",
            "scored_response_count",
            "average_automated_score",
            "objective_match_count",
            "objective_comparison_count",
            "manual_review_count",
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary["csv_rows"])

    print("\nLOCALMIND EVALUATOR V3.1")
    print("=" * 55)
    print("Input records:", len(evaluations))
    print("Models:", len({item["model"] for item in evaluations}))
    print("Questions:", len(question_map))
    print("Manual reviews:", summary["overall"]["manual_review_required"])
    print("Unscored responses:", summary["overall"]["failed_or_unscored"])

    print("\nMODEL / TYPE SUMMARY")
    print("-" * 55)

    for model, types in summary["models"].items():
        print(f"\n{model}")

        for evaluation_type, stats in types.items():
            print(
                f"  {evaluation_type:15} "
                f"responses={stats['response_count']:3} "
                f"score={str(stats['average_automated_score']):>6} "
                f"manual={stats['manual_review_count']:3}"
            )

    print("\nOUTPUT FILES")
    print("-" * 55)
    print("Evaluations:", evaluation_path)
    print("Summary:", summary_path)
    print("CSV:", csv_path)
    print("\nEvaluation completed successfully.")
    print("NOTE: Automated scores are not verified accuracy.")


if __name__ == "__main__":
    main()
