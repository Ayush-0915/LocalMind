from pathlib import Path
from statistics import mean
import pymupdf
import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from pytesseract import Output

PDF = Path("phase5/benchmark_data/actual_pdf_v1/raw_pdfs/ESI Assignment  5.pdf")
OUT = Path("phase5/benchmark_data/actual_pdf_v1/ocr_test/preprocessing")
TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

OUT.mkdir(parents=True, exist_ok=True)
pytesseract.pytesseract.tesseract_cmd = TESSERACT

doc = pymupdf.open(PDF)
pix = doc[1].get_pixmap(matrix=pymupdf.Matrix(300/72, 300/72), alpha=False)
original = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

gray = ImageOps.grayscale(original)
contrast = ImageEnhance.Contrast(gray).enhance(2.0)
contrast = ImageOps.autocontrast(contrast, cutoff=1)

threshold = contrast.point(lambda p: 255 if p > 175 else 0)

variants = {
    "01_grayscale": gray,
    "02_contrast": contrast,
    "03_threshold": threshold
}

for name, image in variants.items():
    image.save(OUT / f"{name}.png")

    data = pytesseract.image_to_data(
        image,
        lang="eng",
        config="--oem 3 --psm 6",
        output_type=Output.DICT
    )

    words, scores = [], []

    for word, conf in zip(data["text"], data["conf"]):
        try:
            score = float(conf)
        except (ValueError, TypeError):
            continue

        if word.strip() and score >= 0:
            words.append(word.strip())
            scores.append(score)

    text = " ".join(words)
    avg = mean(scores) if scores else 0

    (OUT / f"{name}.txt").write_text(text, encoding="utf-8")

    print(f"\n{name}")
    print("Words:", len(words))
    print("Average confidence:", round(avg, 2))
    print("Preview:", text[:500])

print("\nSaved all preprocessing variants to:", OUT)
