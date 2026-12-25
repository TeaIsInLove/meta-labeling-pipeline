"""Check that every number in README.md comes from a row in runs/results.csv.

Prints each number with the CSV cell it matches. Exits 1 if any has no match,
or if results.csv is missing while the README quotes a result.

A match means the value exists somewhere in the CSV, not that it is the right
metric. Read the printed column names. Numbers written as words are not checked.
"""
import csv
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Numbers that are not results. They are printed as "ignored", never hidden.
NOT_RESULTS = re.compile(r"Ch\. \d+|§\d+(?:\.\d+)*|\bF1\b|Stage \d+ of \d+")
NUMBER = re.compile(r"(?<!\d)(?:(?<![\w)])[-−])?\d+(?:,\d{3})*(?:\.\d+)?%?")


def readme_numbers(text):
    """Return (quoted, ignored), each a list of (line number, text)."""
    quoted, ignored, in_code = [], [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            ignored += [(n, f"{m} (code block)") for m in NUMBER.findall(line)]
            continue
        ignored += [(n, m) for m in NOT_RESULTS.findall(line)]
        quoted += [(n, m) for m in NUMBER.findall(NOT_RESULTS.sub(" ", line))]
    return quoted, ignored


def result_cells(path):
    """Return (CSV line, column, value) for every numeric cell."""
    cells = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for col, raw in row.items():
                try:
                    value = Decimal(raw)
                except (InvalidOperation, TypeError):
                    continue
                if value.is_finite():
                    cells.append((reader.line_num, col, value))
    return cells


def matches(text, cells):
    """Cells equal to the README number at the precision it is written with.

    Plain integers must match exactly. A percentage may be stored as 12.3 or 0.123.
    """
    pct = text.endswith("%")
    num = Decimal(text.rstrip("%").replace(",", "").replace("−", "-"))
    places = -num.as_tuple().exponent
    tol = Decimal(0) if places == 0 and not pct else Decimal(5).scaleb(-places - 1)
    return [c for c in cells
            if abs(c[2] - num) <= tol or (pct and abs(c[2] * 100 - num) <= tol)]


def main(readme=ROOT / "README.md", results=ROOT / "runs" / "results.csv"):
    quoted, ignored = readme_numbers(Path(readme).read_text(encoding="utf-8"))
    exists = Path(results).exists()
    cells = result_cells(results) if exists else []

    print("results.csv     :", f"{len(cells)} numeric cells" if exists else "MISSING")
    for n, text in ignored:
        print(f"ignored         : README:{n}  {text}")

    bad = 0
    for n, text in quoted:
        hits = matches(text, cells)
        bad += not hits
        where = "; ".join(f"csv line {r} {c}={v}" for r, c, v in hits) or "NO MATCHING ROW"
        print(f"{'ok      ' if hits else 'MISMATCH'}        : README:{n}  {text}  -> {where}")

    print(f"result numbers  : {len(quoted)}, mismatches: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
