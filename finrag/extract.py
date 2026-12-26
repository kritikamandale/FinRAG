"""Keep the prose, original table and labeled row records tied to PDF pages."""
import re
from pathlib import Path

import pdfplumber
import pymupdf
from langchain_text_splitters import TextSplitter


def clean(s):
    return " ".join((s or "").split())


class PageSplitter(TextSplitter):
    """Operate on one narrative page at a time using the index tokenizer."""

    def __init__(self, tokenizer, size=350, overlap=50):
        super().__init__(chunk_size=size, chunk_overlap=overlap)
        self.tokenizer = tokenizer

    def split_text(self, text):
        return list(_windows(text, self.tokenizer, self._chunk_size, self._chunk_overlap))


def chunks(text, tokenizer, size=350, overlap=50):
    yield from PageSplitter(tokenizer, size, overlap).split_text(text)


def _windows(text, tokenizer, size, overlap):
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than the window.")
    spans = list(re.finditer(r"\S+", text))
    if not spans:
        return
    counts = [len(e.ids) for e in tokenizer.encode_batch(
        [s.group() for s in spans], add_special_tokens=False)]
    start = 0
    while start < len(spans):
        end, total = start, 0
        while end < len(spans) and total + counts[end] <= size:
            total += counts[end]
            end += 1
        if end == start:
            raise ValueError("Oversized token group in PDF.")
        yield text[spans[start].start():spans[end-1].end()]
        if end == len(spans):
            return
        next_start, kept = end, 0
        while next_start > start+1 and kept + counts[next_start-1] <= overlap:
            kept += counts[next_start-1]
            next_start -= 1
        start = next_start


def parse_table(raw, caption, page, table_id):
    rows = [[clean(c) for c in row] for row in raw]
    if len(rows) < 2 or len(rows[0]) < 2:
        return [], None
    headers = rows[0][1:]
    rows = [rows[0]] + [row for row in rows[1:] if row != rows[0]]
    if len(rows)<2:
        return [],None
    if not all(headers) or len(set(headers)) != len(headers):
        return [], None
    if any(len(row) != len(headers)+1 or not row[0] for row in rows[1:]):
        return [], None
    lines = [" | ".join(row) for row in rows]
    lines.insert(1, " | ".join(["---"] * len(rows[0])))
    records = []
    for label, *cells in rows[1:]:
        values = dict(zip(headers, cells))
        text = f"{caption} / {label} / " + " ; ".join(
            f"{k} = {v or '[empty]'}" for k, v in values.items())
        records.append(dict(kind="row", page=page, parent=table_id, label=label,
                            values=values, caption=caption, text=text))
    return records, "\n".join([caption] + lines)


def borderless(text, page):
    """Recover aligned annual statements with explicit scale and year columns."""
    lines = [clean(line) for line in text.splitlines()]
    for i, line in enumerate(lines[:16]):
        dated = re.fullmatch(r"((?:year[s]? ended )?[a-z]+ \d{1,2},) ((?:20\d\d ){1,4}20\d\d)", line, re.I)
        if dated:
            lines[i:i+1] = [dated[1], dated[2]]
            break
    # A statement may print the measurement scale and year headings on one line.
    for i, line in enumerate(lines[:16]):
        match = re.fullmatch(r"(\(.*\bin (?:millions|thousands|billions)\b.*\)) ((?:20\d\d ){1,4}20\d\d)", line, re.I)
        if match:
            lines[i:i+1] = [match[1], match[2]]
            break
    # Some balance sheets repeat a full fiscal end date for every column.
    date = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}, (20\d\d)"
    for i, line in enumerate(lines[:16]):
        if re.fullmatch(fr"{date}(?: {date}){{1,4}}", line, re.I):
            lines[i] = " ".join(re.findall(date, line, re.I))
    headers = [i for i, line in enumerate(lines)
               if re.fullmatch(r"(?:20\d\d ){1,4}20\d\d", line)]
    if len(headers)>1 and all(lines[i]==lines[headers[0]] and
                              "continued" in " ".join(lines[max(0,i-4):i]).lower() for i in headers[1:]):
        for i in headers[1:]:
            lines[i]=""
        headers=headers[:1]
    if len(headers) != 1 or headers[0] > 15:
        return [], None, text
    start = headers[0]
    caption = clean(" ".join(lines[:start])).replace("do llars", "dollars")
    if not re.search(r"in (millions|thousands|billions)", caption, re.I):
        return [], None, text
    years = lines[start].split()
    if len(set(years)) != len(years) or re.search(r"quarter|months ended|year.to.date",caption,re.I):
        return [], None, text
    rows = [["Metric", *years]]
    section = ""
    used = set()
    amount = r"(?:\(?-?\d[\d,]*(?:\.\d+)?\)?|—|-)"
    for i in range(start+1, len(lines)):
        line = lines[i]
        if line.endswith(":"):
            section = line
            continue
        cols = line.replace("$", "").split()
        cells = cols[-len(years):]
        label = re.sub(r"(?:\s*\.){3,}$", "", " ".join(cols[:-len(years)])).strip()
        if line and (not label or label.lower().startswith("total ")):
            section = ""
        if not label or not label[0].isalpha() or not all(re.fullmatch(amount,v) for v in cells):
            continue
        if re.search(r"\d$", label):
            continue
        if section:
            label = f"{section} {label}"
        rows.append([label, *cells])
        used.add(i)
    if len(rows) < 4:
        return [], None, text
    found, parent = parse_table(rows, caption, page, f"p{page}auto")
    if not found:
        return [], None, text
    return found, parent, "\n".join(v for i,v in enumerate(lines) if i not in used)


def _possible_grid(page):
    """Conservative upper bound on vertical edges for the default line finder.

    Combine all drawing bounds, even across different x coordinates. A band
    shorter than pdfplumber's minimum edge cannot supply a vertical rule.
    Ambiguous geometry always goes through the full table finder.
    """
    try:
        paths = page.get_drawings()
        bands = sorted((p["rect"].y0, p["rect"].y1) for p in paths)
    except (RuntimeError, ValueError, KeyError, AttributeError):
        return True
    start = end = float("-inf")
    for top, bottom in bands:
        if top > end + 3.1:
            start = top
        end = max(end, bottom)
        if end - start >= 2.9:
            return True
    return False


def extract(path: Path, tokenizer, baseline=False, *, on_page=None, screen_grids=False):
    records, parents, warnings = [], {}, []
    with pymupdf.open(path) as doc, pdfplumber.open(path) as report:
        for number, page in enumerate(doc, 1):
            source = report.pages[number-1]
            boxes = []
            if not baseline and not page.rotation and tuple(page.cropbox) == tuple(page.mediabox):
                tables = source.find_tables() if not screen_grids or _possible_grid(page) else ()
                for i, table in enumerate(tables):
                    box = table.bbox
                    above = source.crop((0, max(0, box[1]-65), source.width, box[1]),
                                        strict=False).extract_text() if box[1] > 0 else ""
                    parent = f"p{number}t{i}"
                    rows, markdown = parse_table(table.extract(), clean(above), number, parent)
                    if not rows or any(len(tokenizer.encode(r["text"]).ids) > 512 for r in rows):
                        warnings.append(f"Page {number}: ambiguous or wide table retained as text.")
                        continue
                    parents[parent] = markdown
                    boxes.append(box)
                    records.extend(rows)
            elif not baseline:
                warnings.append(f"Page {number}: rotated or cropped page retained as text.")
            if baseline or not boxes:
                text = page.get_text("text", sort=True)
                if not baseline:
                    rows, parent, remaining = borderless(text, number)
                    if rows and all(len(tokenizer.encode(r["text"]).ids) <= 512 for r in rows):
                        parents[rows[0]["parent"]] = parent
                        records.extend(rows)
                        text = remaining
            else:
                words = page.get_text("words", sort=True)
                text = " ".join(w[4] for w in words if not any(
                    x0 <= (w[0]+w[2])/2 <= x1 and y0 <= (w[1]+w[3])/2 <= y1
                    for x0, y0, x1, y1 in boxes))
            if not text.strip() and not boxes:
                warnings.append(f"Page {number}: empty or scanned. OCR is not enabled.")
            for chunk in chunks(text.strip(), tokenizer):
                records.append(dict(kind="text", page=number, text=chunk))
            source.close()
            if on_page is not None:
                on_page(records)
    if not records:
        raise ValueError("No searchable content. Choose a digital PDF with selectable text.")
    return records, parents, warnings
