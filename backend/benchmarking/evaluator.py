
import argparse
import csv
import json
import math
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

DEFAULT_DATASET = BASE_DIR / "datasets" / "academic_benchmark.json"
DEFAULT_RESULTS = BASE_DIR / "results" / "multi_model"
OUTPUT_DIR = BASE_DIR / "results" / "evaluations"


def normalize(text):
    """Normalize text for basic deterministic comparisons."""
    text = str(text).lower()
    return re.sub(r"[^a-z0-9]+", "", text)


def numeric_match(response, expected, tolerance=0):
    """Check numerical answers, including simple fractions."""

    expected = float(expected)
    numbers = re.findall(r"-?\d+(?:\.\d+)?", response)

    values = [float(n) for n in numbers]

    # Support simple fractions such as 1/2.
    fractions = re.findall(
        r"(-?\d+)\s*/\s*(\d+)",
        response
    )

    for numerator, denominator in fractions:
        if int(denominator) != 0:
            values.append(int(numerator) / int(denominator))

    return any(
        math.isclose(
            value,
            expected,
            rel_tol=0,
            abs_tol=float(tolerance)
        )
        for value in values
    )


def exact_match(response, key_points):
    """Check whether required answer phrases appear."""
    normalized_response = normalize(response)

    matches = [
        point for point in key_points
        if normalize(point) in normalized_response
    ]

    return matches


def code_output_match(response, expected):
    """Check expected programming output as a complete token."""
    pattern = (
        r"(?<![A-Za-z0-9_])"
        + re.escape(str(expected))
        + r"(?![A-Za-z0-9_])"
    )

    return bool(
        re.search(pattern, response, flags=re.IGNORECASE)
    )


def evaluate_response(result, question):
    response = result.get("response", "").strip()

    if not result.get("success") or not response:
        return {
            "score": 0,
            "matched_points": [],
            "missing_points": question.get("key_points", []),
            "evaluation_type": question["evaluation_type"],
            "manual_review_required": True,
            "evaluation_status": "failed_inference",
        }

    evaluation_type = question["evaluation_type"]
    key_points = question.get("key_points", [])

    matched = []
    missing = []
    manual_review = False

    if evaluation_type == "numeric":

        expected = question["expected_value"]
        tolerance = question.get("tolerance", 0)

        passed = numeric_match(
            response,
            expected,
            tolerance
        )

        score = 100 if passed else 0

        matched = [str(expected)] if passed else []
        missing = [] if passed else [str(expected)]

    elif evaluation_type == "code_output":

        expected = question["expected_output"]

        passed = code_output_match(
            response,
            expected
        )

        score = 100 if passed else 0

        matched = [str(expected)] if passed else []
        missing = [] if passed else [str(expected)]

    elif evaluation_type in ("exact", "rubric", "reasoning"):

        matched = exact_match(response, key_points)

        missing = [
            point for point in key_points
            if point not in matched
        ]

        if key_points:
            score = round(
                len(matched) / len(key_points) * 100,
                2
            )
        else:
            score = 0

        # Keyword coverage is not semantic understanding.
        # Human review is required for conceptual/reasoning answers.
        manual_review = evaluation_type in (
            "rubric",
            "reasoning"
        )

    else:
        score = 0
        manual_review = True
        missing = key_points

    return {
        "score": score,
        "matched_points": matched,
        "missing_points": missing,
        "evaluation_type": evaluation_type,
        "manual_review_required": manual_review,
        "evaluation_status": (
            "automated_provisional"
            if not manual_review
            else "requires_human_review"
        ),
    }


def load_results(input_file):
    results = []

    with open(input_file, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                results.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                )

    return results


def build_summary(evaluations):
    grouped = defaultdict(list)
    category_grouped = defaultdict(list)

    for item in evaluations:
        model = item["model"]
        category = item["category"]

        grouped[model].append(item)
        category_grouped[(model, category)].append(item)

    model_summary = []

    for model, items in grouped.items():

        scores = [item["score"] for item in items]

        model_summary.append({
            "model": model,
            "total_answers": len(items),
            "average_automated_score": round(
                sum(scores) / len(scores), 2
            ) if scores else 0,
            "successful_answers": sum(
                item["success"] for item in items
            ),
            "failed_answers": sum(
                not item["success"] for item in items
            ),
            "human_review_required": sum(
                item["manual_review_required"]
                for item in items
            ),
        })

    category_summary = []

    for (model, category), items in category_grouped.items():

        scores = [item["score"] for item in items]

        category_summary.append({
            "model": model,
            "category": category,
            "question_count": len(items),
            "average_score": round(
                sum(scores) / len(scores), 2
            ) if scores else 0,
        })

    return {
        "models": model_summary,
        "categories": category_summary,
    }


def main():
    parser = argparse.ArgumentParser(
        description="LocalMind benchmark accuracy evaluator"
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="JSONL benchmark results file"
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET
    )

    args = parser.parse_args()

    if args.input:
        input_file = args.input
    else:
        files = list(DEFAULT_RESULTS.glob("*_results.jsonl"))

        if not files:
            raise FileNotFoundError(
                "No benchmark JSONL files found."
            )

        input_file = max(
            files,
            key=lambda path: path.stat().st_mtime
        )

    if not input_file.exists():
        raise FileNotFoundError(input_file)

    with open(args.dataset, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    question_map = {
        question["id"]: question
        for question in dataset["questions"]
    }

    results = load_results(input_file)
    evaluations = []

    for result in results:

        question_id = result["question_id"]

        if question_id not in question_map:
            raise ValueError(
                f"Question ID not found: {question_id}"
            )

        question = question_map[question_id]

        evaluation = evaluate_response(
            result,
            question
        )

        evaluations.append({
            "model": result["model"],
            "question_id": question_id,
            "category": result["category"],
            "repetition": result["repetition"],
            "success": result["success"],
            "score": evaluation["score"],
            "matched_points": evaluation["matched_points"],
            "missing_points": evaluation["missing_points"],
            "evaluation_type": evaluation["evaluation_type"],
            "manual_review_required": evaluation[
                "manual_review_required"
            ],
            "evaluation_status": evaluation[
                "evaluation_status"
            ],
        })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    evaluation_file = (
        OUTPUT_DIR / f"{timestamp}_evaluations.json"
    )

    summary_file = (
        OUTPUT_DIR / f"{timestamp}_summary.json"
    )

    csv_file = (
        OUTPUT_DIR / f"{timestamp}_summary.csv"
    )

    summary = build_summary(evaluations)

    evaluation_file.write_text(
        json.dumps(
            evaluations,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    summary_file.write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    with open(
        csv_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "model",
                "total_answers",
                "average_automated_score",
                "successful_answers",
                "failed_answers",
                "human_review_required",
            ]
        )

        writer.writeheader()
        writer.writerows(summary["models"])

    print("\n========== LOCALMIND EVALUATION ==========")
    print(f"Input file: {input_file}")
    print(f"Evaluated responses: {len(evaluations)}")

    print("\nModel scores:")

    for model in summary["models"]:
        print(
            f"{model['model']}: "
            f"{model['average_automated_score']}% "
            f"({model['total_answers']} responses)"
        )

    print("\nHuman review required:")
    print(sum(
        item["manual_review_required"]
        for item in evaluations
    ))

    print("\nSaved files:")
    print(evaluation_file)
    print(summary_file)
    print(csv_file)

    print("\nEvaluation completed successfully.")


if __name__ == "__main__":
    main()
