import csv
import random
from collections import defaultdict
from pathlib import Path

BASE = Path("backend/results/evaluations_v3_1_full")

SOURCE = BASE / "objective_reconciliation_306.csv"
OUTPUT = BASE / "phase2_unflagged_audit_sample.csv"

SEED = 20261215
SAMPLE_PER_GROUP = 5

with SOURCE.open("r", encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

unflagged = [
    r for r in records
    if r["review_source"] == "automated_unflagged"
]

groups = defaultdict(list)

for r in unflagged:
    groups[(r["model"], r["evaluation_type"])].append(r)

rng = random.Random(SEED)
selected = []

print("=" * 75)
print("PHASE 2 — UNFLAGGED OBJECTIVE AUDIT SAMPLING")
print("=" * 75)

for group in sorted(groups):
    available = groups[group]
    sample_size = min(SAMPLE_PER_GROUP, len(available))

    if sample_size == 0:
        continue

    sample = rng.sample(available, sample_size)
    selected.extend(sample)

    print(
        f"{group[0]:15} {group[1]:12} "
        f"available={len(available):2} sampled={sample_size:2}"
    )

selected.sort(key=lambda r: (
    r["model"],
    r["evaluation_type"],
    r["question_id"],
    int(r["repetition"])
))

if not selected:
    raise ValueError("No records selected.")

fields = list(selected[0].keys())

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(selected)

print("\nTOTAL UNFLAGGED:", len(unflagged))
print("TOTAL SELECTED:", len(selected))
print("GROUPS:", len(groups))
print("MAXIMUM PER GROUP:", SAMPLE_PER_GROUP)
print("RANDOM SEED:", SEED)
print("\nSAVED:", OUTPUT.resolve())
print("Original reconciliation file preserved.")
