from pathlib import Path
import pymupdf
import pytesseract
from PIL import Image
from pytesseract import Output
from statistics import mean

PDF = Path("phase5/benchmark_data/actual_pdf_v1/raw_pdfs/ESI Assignment  5.pdf")
TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
OUTPUT = Path("phase5/benchmark_data/actual_pdf_v1/ocr_test")

OUTPUT.mkdir(parents=True, exist_ok=True)
pytesseract.pytesseract.tesseract_cmd = TESSERACT

doc = pymupdf.open(PDF)
page_number = 2

if len(doc) < page_number:
    raise ValueError("PDF does not contain page 2.")

page = doc[page_number - 1]
pix = page.get_pixmap(matrix=pymupdf.Matrix(300 / 72, 300 / 72), alpha=False)
image_path = OUTPUT / "assignment5_page2.png"
pix.save(image_path)

image = Image.open(image_path)

data = pytesseract.image_to_data(
    image,
    lang="eng",
    config="--oem 3 --psm 6",
    output_type=Output.DICT
)

words = []
confidences = []

for word, confidence in zip(data["text"], data["conf"]):
    word = word.strip()
    try:
        score = float(confidence)
    except (ValueError, TypeError):
        continue

    if word and score >= 0:
        words.append(word)
        confidences.append(score)

text = " ".join(words)
confidence = mean(confidences) if confidences else 0

(OUTPUT / "assignment5_page2_ocr.txt").write_text(
    text, encoding="utf-8"
)

print("PDF:", PDF.name)
print("Page:", page_number)
print("Image dimensions:", image.size)
print("Recognized words:", len(words))
print("Average OCR confidence:", round(confidence, 2))
print("\n--- RECOGNIZED TEXT ---\n")
print(text)
print("\n--- OUTPUT FILES ---")
print(image_path)
print(OUTPUT / "assignment5_page2_ocr.txt")
