from pathlib import Path
from statistics import mean
import pytesseract
from PIL import Image
from pytesseract import Output

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

image = Image.open(
    "phase5/benchmark_data/actual_pdf_v1/ocr_test/assignment5_page2.png"
).convert("L")

for mode in [3, 4, 6, 11, 12]:
    data = pytesseract.image_to_data(
        image,
        config=f"--oem 3 --psm {mode}",
        output_type=Output.DICT
    )

    scores = []
    words = []

    for word, conf in zip(data["text"], data["conf"]):
        try:
            score = float(conf)
        except (ValueError, TypeError):
            continue

        if word.strip() and score >= 0:
            words.append(word.strip())
            scores.append(score)

    print(
        f"PSM {mode}: words={len(words)}, "
        f"confidence={mean(scores) if scores else 0:.2f}"
    )
