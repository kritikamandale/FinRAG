"""Scoped LCEL pipeline. The HTTP layer only resolves catalog IDs and streams events."""

import re
from decimal import Decimal

from langchain_core.runnables import RunnableBranch, RunnableLambda
from langsmith import tracing_context

from .answers import MISSING, gemini, local
from .finance import calculate, financial
from .narrative import extracts
from .query import parse
from .retrievers import ReportRetriever


def _scope(request):
    reports = request["reports"]
    question = request["question"].strip()
    if not question or not reports or request["k"] < 1:
        raise ValueError("Choose a report and enter a question.")
    documents = []
    seen = set()
    for key, title, path, report in reports:
        if key in seen:
            raise ValueError("Duplicate selection")
        seen.add(key)
        if report.data:
            doc = report.data["document"]
            if (
                doc["source_document"] != path.name
                or doc["company"] != title
                or doc["document_id"] != path.stem
                or doc["fiscal_year"] != int(path.stem[-4:])
            ):
                raise ValueError("Report metadata mismatch")
            documents.append(report.data)
    plan = parse(request["question"], [d["document"] for d in documents])
    return {
        **request,
        "question": question,
        "plan": plan,
        "documents": documents if len(documents) == len(reports) else [],
    }


def _structured(state):
    docs = state["documents"]
    result = financial(state["question"], docs, state["cloud"], plan=state["plan"]) if docs else None
    return {**state, "result": result}


def _render(state):
    result = state["result"]
    answer = result["answer"]
    rows = result["used"]
    if not rows:
        reason = result["debug"]["reason"] or "Unable to verify all requested figures."
        return dict(answer=MISSING + " " + reason, sources=result["sources"])
    if state["plan"].kind == "calculation" or len(result["values"]) < len(rows):
        answer = "Calculated · " + answer
    for detail in result.get("substitutions", ()):
        answer += "\n" + detail
    # Calculated context belongs to presentation, never the list of reported cells.
    if len(rows) == 2 and all(r["metric"] == "revenue" for r in rows) and len(result["values"]) == 2:
        prior, current = sorted(rows, key=lambda r: r["year"])
        if (
            prior["company"] == current["company"]
            and current["year"] == prior["year"] + 1
            and prior["currency"] == current["currency"]
            and prior["unit"] == current["unit"]
        ):
            difference = abs(Decimal(current["value"]) - Decimal(prior["value"]))
            answer += f"\nCalculated absolute difference |FY{current['year']} − FY{prior['year']}| = {difference:,} {current['currency']} {current['unit']}"
            growth = calculate("revenue growth", [current, prior])
            if growth is not None:
                answer += f"\nCalculated revenue growth = {growth[0]}% ({growth[2]})"
            else:
                answer += "\nRevenue growth unavailable."
    return {"answer": answer, "sources": result["sources"]}


def _retrieve(state):
    current = state["reports"][0][3]
    retriever = ReportRetriever(report=current, k=state["k"], adaptive=bool(current.data))
    docs = retriever.invoke(state["question"])
    hits = [dict(d.metadata, text=d.page_content) for d in docs]
    return {**state, "hits": hits, "passages": retriever.passages}


def _passage_answer(state):
    key, title, path, current = state["reports"][0]
    hits = state["hits"]
    question = state["question"]
    if current.data:
        hits = state["passages"]
        if any(
            not any(str(y) in h["text"] for h in hits)
            for y in state["plan"].years
            if y != current.data["document"]["fiscal_year"]
        ):
            return dict(
                answer=MISSING + " The passages do not verify the requested fiscal period.", sources=[]
            )
        answer, ids = extracts(question, hits, state["cloud"])
    else:
        answer = gemini(question, hits, current.meta["parents"]) if state["cloud"] else local(question, hits)
        ids = None
    cited = {int(p) for p in re.findall(r"\[PDF p\. (\d+)\]", answer)}
    if not cited or not cited.issubset({h["page"] for h in hits}):
        answer, cited = MISSING, set()
    if cited and current.data:
        answer = f"{title} · FY{current.data['document']['fiscal_year']}\n" + answer
    sources = [
        dict(
            page=h["page"],
            text=h["text"],
            kind=h["kind"],
            cited=h["page"] in cited and (ids is None or f"S{i}" in ids),
            record_id=f"{path.stem}:{h['id']}",
            score=h["score"],
            source_url=h.get("source_url"),
            company=title,
            year=h.get("fiscal_year"),
            report=key,
            document=path.name,
            section=h.get("table_title") or h.get("section_title") or h.get("statement_type"),
        )
        for i, h in enumerate(hits)
    ]
    return dict(answer=answer, sources=sources)


pipeline = (
    RunnableLambda(_scope)
    | RunnableLambda(_structured)
    | RunnableBranch(
        (lambda state: state["result"] is not None, RunnableLambda(_render)),
        (
            lambda state: len(state["reports"]) != 1,
            RunnableLambda(
                lambda _: dict(answer=MISSING + " Compare a supported annual statement metric.", sources=[])
            ),
        ),
        RunnableLambda(_retrieve) | RunnableLambda(_passage_answer),
    )
)


def ask_reports(question, reports, cloud=False, k=5):
    with tracing_context(enabled=False):
        return pipeline.invoke(dict(question=question, reports=reports, cloud=cloud, k=k))
