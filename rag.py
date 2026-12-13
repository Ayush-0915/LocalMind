"""Offline search over the student's own notes (BM25, no embedding model needed)."""
import math
import re
from collections import Counter

STOPWORDS = set("a an and are as at be by for from how in is it of on or that the this to was what "
                "when where which who why with explain define me my please".split())


def tokenize(text):
    words = re.findall(r"""[^\s.,;:!?()\[\]{}<>"'`/\\|=*#\-।]+""", text.lower())
    return [w for w in words if w not in STOPWORDS]


def chunk(text, size=180, overlap=40):
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def read_file(name, file):
    """Return [(label, text)] for a PDF, TXT or MD file."""
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return [(f"{name}, page {i}", page.extract_text() or "")
                for i, page in enumerate(PdfReader(file).pages, 1)]
    return [(name, file.read().decode("utf-8", errors="ignore"))]


class NotesIndex:
    def __init__(self, documents):
        self.chunks = [(label, c) for label, text in documents for c in chunk(text)]
        self.counts = [Counter(tokenize(c)) for _, c in self.chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.avg = sum(self.lengths) / max(len(self.lengths), 1) or 1
        self.df = Counter(word for c in self.counts for word in c)

    def search(self, query, k=4, k1=1.5, b=0.75):
        n = len(self.chunks)
        scored = []
        for i, counts in enumerate(self.counts):
            score = 0.0
            for word in set(tokenize(query)):
                tf = counts.get(word, 0)
                if tf:
                    idf = math.log(1 + (n - self.df[word] + 0.5) / (self.df[word] + 0.5))
                    score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * self.lengths[i] / self.avg))
            if score:
                scored.append((score, i))
        return [self.chunks[i] for _, i in sorted(scored, reverse=True)[:k]]
