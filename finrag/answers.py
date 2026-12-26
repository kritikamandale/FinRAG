"""Offline evidence reader and optional Gemini generation with citation checks."""

import re

from .provider import PASSAGE_PROMPT, TABLE_RULES, generate

MISSING = "Insufficient evidence in the retrieved pages."
YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%?")
STOP = set(
    "a the for what did was were how why is are an of in to its report company's company "
    "much does it and on this fiscal year fy show give me by from with".split()
)


def words(s):
    return set(re.findall(r"[a-z]+", s.lower())) - STOP


def local(question, hits):
    years = set(YEAR.findall(question))
    terms = words(question)
    if terms & {"forecast", "forecasts", "predict", "prediction", "expected", "projected"}:
        return MISSING
    lines = []
    for r in hits:
        if r["kind"] != "row" or not words(r["label"]) or not words(r["label"]) <= terms:
            continue
        cells = [(h, v) for h, v in r["values"].items() if not years or years.intersection(YEAR.findall(h))]
        if not cells or not years <= set(YEAR.findall(" ".join(h for h, v in cells))):
            continue
        if any(v.strip() in ("", "—", "-", "–") for h, v in cells):
            continue
        values = ", ".join(f"{h} = {v}" for h, v in cells)
        lines.append(f"{r['label']} ({r['caption']}): {values} [PDF p. {r['page']}]")
    if lines and not terms.intersection({"explain", "reason", "cause"}) and "why" not in question.lower():
        return "\n".join(lines)
    prior = len(lines)
    for r in hits:
        if r["kind"] != "text":
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", r["text"]):
            if terms & words(sentence) and years <= set(YEAR.findall(sentence)):
                lines.append(f"Extract [PDF p. {r['page']}]: {sentence}")
        if len(lines) > prior:
            break
    if prior and len(lines) == prior:
        lines.append("No supporting explanation found.")
    return "\n".join(lines) or MISSING


def evidence(hits, parents):
    records = {}
    seen = set()
    for r in hits:
        text = r["text"]
        pid = r.get("parent")
        if pid and pid not in seen and len(parents[pid]) <= 1800:
            text += "\n" + parents[pid]
            seen.add(pid)
        records[r["id"]] = dict(page=r["page"], text=text)
    return records


def verify(claims, records):
    if not isinstance(claims, list) or not claims:
        return MISSING
    output = []
    for item in claims:
        if not isinstance(item, dict) or not isinstance(item.get("claim"), str):
            return MISSING
        source = item.get("id")
        if not isinstance(source, str) or source not in records:
            return MISSING
        claim = item["claim"].strip()
        record = records[source]
        if (
            not claim
            or re.search(r"\[|\]|\bPDF p\.", claim, re.I)
            or not set(NUMBER.findall(claim)) <= set(NUMBER.findall(record["text"]))
        ):
            return MISSING
        # Restore explicit scale only for a matched monetary table cell.
        text = record["text"].split("\n")[0]
        scale = re.search(r"dollars in (thousands|millions|billions)", text, re.I)
        if scale and " / " in text and "per share" not in claim.lower():
            label = text.split(" / ")[-2].lower()
            amounts = re.findall(r"= \$?\(?(-?[\d,]+(?:\.\d+)?)", text)
            if not re.search(r"shares outstanding|per .*share|per share|percent", label) and set(
                amounts
            ) & set(NUMBER.findall(claim)):
                units = re.findall(r"\b(thousand|million|billion)s?\b", claim.lower())
                if any(u != scale[1].lower()[:-1] for u in units):
                    return MISSING
                if not units:
                    claim = claim.rstrip(".") + " (dollars in " + scale[1].lower() + ")."
        output.append(f"{claim} [PDF p. {record['page']}]")
    return "\n".join(output)


def period_guard(question, records, answer):
    """Block silent substitutions of a different year in a financial lookup."""
    years = set(YEAR.findall(question))
    if not years or answer == MISSING:
        return answer
    evidence_years = set(YEAR.findall(" ".join(r["text"] for r in records.values())))
    if not years <= evidence_years:
        return MISSING
    stated = set(YEAR.findall(re.sub(r"\[PDF p\. \d+\]", "", answer)))
    if stated and not years.intersection(stated):
        return MISSING
    return answer


def gemini(question, hits, parents):
    records = evidence(hits, parents)
    payload = dict(question=question, records=records)
    if hits and hits[0].get("company"):
        payload.update(company=hits[0]["company"], report_year=hits[0]["fiscal_year"])
    claims = generate(
        PASSAGE_PROMPT,
        payload,
        records,
        "claim",
        table_rules=TABLE_RULES if any(r["kind"] == "row" for r in hits) else "",
    )
    return period_guard(question, records, verify(claims, records))
