"""Statement figures read straight from the report PDFs, as an independent source of truth.

Uses PDFium text and its own label patterns. It never imports the engine or its ledger, so an
extraction mistake in FinRAG cannot repeat itself here.
"""

import re
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/paints/source"
CACHE = ROOT / "data/reference"
NUMBER = re.compile(r"\(?-?\s?\d[\d,]*(?:\.\d+)?\s?\)?|(?<![\w])[-–—](?![\w])")
TO_CRORE = {"crore": Fraction(1), "lakh": Fraction(1, 100), "million": Fraction(1, 10), "thousand": Fraction(1, 10000)}
ITEM = r"(?:\(?(?:[ivx]+|[a-z]|\d{1,2})(?:[.)]+\s*|\s+))*"
END = r"(?:\s*[\(\[][^\d()]*[\)\]])?[\s:\-–.…]*(?=[\d(\-–—]|note|a\b|$)"
LABELS = {
    "profit": {
        "revenue": r"(?:total )?revenue from operations?(?: \(net\))?",
        "other income": r"other income",
        "raw materials": r"costs? of (?:raw )?materials?(?: and components)? consumed",
        "employee expenses": r"employee benefits? expenses?",
        "finance costs": r"finance costs?",
        "depreciation": r"depreciation,? (?:(?:and|&) )?(?:amorti[sz]ation|impairment)?(?:,? (?:and|&) (?:amorti[sz]ation|impairment))?(?: expenses?)?",
        "PBT": r"(?:profit|loss|\(loss\)|profit ?/ ?\(loss\)|\(loss\) ?/ ?profit)(?: ?/ ?\(?loss\)?)? before tax(?:ation)?",
        "PAT": r"(?:net )?(?:profit|loss|\(loss\))(?: ?/ ?\(?(?:loss|profit)\)?)? (?:for the (?:year|period)|after tax(?:ation)?(?: for the year)?)(?: ?\([a-z]\))?",
    },
    "balance": {
        "inventory": r"inventories",
        "receivables": r"trade receivables",
        "total assets": r"total(?: assets)?(?: \([ivx0-9+ ]+\))?",
        "current assets": r"total current assets",
        "current liabilities": r"total current liabilities",
    },
    "cash": {
        "operating cash flow": r"net cash[^\d]{0,60}operating activities(?:[ .…]*\(?a\)?)?",
    },
}  # fmt: skip


@lru_cache(maxsize=4)
def pages(report):
    path = CACHE / f"{report}.ref"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with pypdfium2.PdfDocument(SOURCE / f"{report}.pdf") as pdf:
            text = [page.get_textpage().get_text_bounded() for page in pdf]
        path.write_text("\f".join(text), encoding="utf8")
    return path.read_text(encoding="utf8").split("\f")


def kinds(text):
    """Which primary statement a page holds. Notes and summaries lack at least one of these lines."""
    t = " ".join(text.lower().split())

    def has(*patterns):
        return all(re.search(p, t) for p in patterns)

    if has(r"(?:ten|10|five|5)[- ]years?(?:'s?)? (?:review|highlights|performance|financial|at a glance|summary)"):
        return  # Summary tables repeat older or rounded figures.
    if has("revenue from operations", "finance costs?", "depreciation", "before tax", "tax expenses?|current tax|deferred tax", "comprehensive income|earnings? per"):
        yield "profit"
    if has("property, plant", "inventories", "trade receivables", "current assets", r"total"):
        yield "balance"
    if has("operating activities", "investing activities|financing activities|working capital", "tax(?:es)? (?:paid|refund)|(?:income|direct) tax", "depreciation"):
        yield "cash"


def unit(text):
    t = text.lower()
    for word, name in ((r"crores?|cr\.?\b", "crore"), (r"lakhs?|lacs?", "lakh"), (r"millions?|mn\b", "million"), (r"thousands?", "thousand")):
        if re.search(r"(?:₹|`|rs\.?|inr|rupees|h|amounts?|all)[^a-z0-9]{0,6}(?:are |is )?(?:in )?(?:indian |rupees )?(?:₹ |inr |rs\.? ?)?(?:in )?(?:" + word + ")", t):
            return name
    return None


def value(token):
    digits = re.sub(r"[^\d.]", "", token)
    if not digits:
        return Fraction(0)
    return -Fraction(digits) if token.strip().startswith(("(", "-", "–")) else Fraction(digits)


def amounts(text):
    """Current and previous year of a printed row, without the note number in front of them."""
    tokens = NUMBER.findall(re.sub(r"\b\d{1,2}\s?(?:\([a-z]\)|[A-Z]\b|\.\d{1,2}\b(?=\s+\S+\s+\S))", " ", text))
    if len(tokens) > 2 and re.fullmatch(r"\d{1,2}", tokens[0].strip()):
        tokens = tokens[1:]
    return [value(t) for t in tokens[:2]] if len(tokens) >= 2 else None


def subtotal(lines, heading):
    """The unlabelled total that closes a balance sheet group: its last bare pair of amounts."""
    for i, line in enumerate(lines):
        if re.fullmatch(ITEM + heading + r":?", line.lower()):
            last = None
            for row in lines[i + 1 : i + 45]:
                if re.match("total(?! outstanding)", row.lower()):
                    break
                if re.fullmatch(r"[\d,.]+ [\d,.]+", row) and ("," in row or "." in row):
                    last = amounts(row)
            return last
    return None


def basis_of(text):
    """From the statement title. Menus and signatures can name the other set of accounts."""
    title = r"\s+(?:statement of (?:profit|cash)|balance sheet|cash flow statement)"
    flat = " ".join(text.lower().split())
    both = {b: len(re.findall(b + title, flat)) for b in ("consolidated", "standalone")}
    return "consolidated" if both["consolidated"] > both["standalone"] else "standalone"


def group(lines, i):
    """Revenue printed as a heading with its parts below, as Asian Paints does."""
    parts = []
    for line in lines[i + 1 : i + 6]:
        if not line:
            continue
        if not re.match(r"(?:\(?[a-z]\)\s*)?(?:revenue from sale|sale of|other operating)", line.lower()):
            break
        row = amounts(re.sub(r"^\D+", "", line))
        if row:
            parts.append(row)
    return [sum(c) for c in zip(*parts)] if len(parts) > 1 else None


def signed(text):
    return bool(re.search(r"for and on behalf|as per our (?:attached )?report|our report of even date|chartered accountants", " ".join(text.lower().split())))


@lru_cache(maxsize=None)
def figures(report):
    """{(basis, metric): [(page, current, previous, printed line)]} in INR crore."""
    found = {}
    for number, text in enumerate(pages(report), 1):
        for kind in kinds(text):
            scale = unit(text)
            if not scale:
                continue
            basis = basis_of(text)
            lines = [re.sub(r"\.{3,}", " ", " ".join(line.split())) for line in text.replace("\x02", "-").splitlines()]
            lines = [" ".join(re.sub(r"=? ?\((?:[IVX]+|[A-Z])(?: ?[-+–] ?(?:[IVX]+|[A-Z]))*\)", " ", line).split()) for line in lines if line.strip()]
            for metric, label in LABELS[kind].items():
                rows = []
                start = 0
                if metric in ("inventory", "receivables"):  # Non-current receivables come first.
                    start = next((i for i, x in enumerate(lines) if re.fullmatch(ITEM + r"current assets:?", x.lower())), 0)
                for i, line in enumerate(lines):
                    if i < start:
                        continue
                    match = re.match(ITEM + label + END, line.lower())
                    if not match:
                        continue
                    row = group(lines, i) if metric == "revenue" else None
                    if row is None:
                        rest = line[match.end() :]
                        if len(NUMBER.findall(rest)) > 4:
                            continue  # A row with many years is a summary, not a statement.
                        row = amounts(rest) or amounts(rest + " " + " ".join(lines[i + 1 : i + 3]))
                    if row:
                        rows.append((row, line))
                if not rows and metric in ("current assets", "current liabilities"):
                    row = subtotal(lines, metric)
                    rows = [(row, metric + " subtotal")] if row else []
                for row, line in rows:
                    now, before = (v * TO_CRORE[scale] for v in row)
                    found.setdefault((basis, metric), []).append((number, now, before, line[:160]))
    # Ratio tables and joint venture summaries repeat some rows. Only the audited statements carry
    # the signature block, and most of their lines are found on one page.
    lines_on = Counter((basis, row[0]) for (basis, _), rows in found.items() for row in rows)
    for (basis, _), rows in found.items():
        rows.sort(key=lambda row: (not signed(pages(report)[row[0] - 1]), -lines_on[basis, row[0]]))
    return found
