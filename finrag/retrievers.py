"""LangChain adapters over the existing financial cell and dense indexes."""

from typing import Any

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import Field

from .index import document
from .query import CATEGORIES
from .statements import SCALES, number


class ReportRetriever(BaseRetriever):
    report: Any
    k: int = 5
    adaptive: bool = False
    passages: list[dict] = Field(default_factory=list)

    def _get_relevant_documents(self, query, *, run_manager):
        if self.adaptive:
            rows, self.passages = self.report.passages.retrieve(query, self.k)
        else:
            rows = self.report.search(query, self.k)
        seen = set()
        docs = []
        for r in rows:
            key = (r["page"], r["text"])
            if key not in seen:
                docs.append(document(r, self.report.meta["source"]))
                seen.add(key)
        return docs


class StatementRetriever(BaseRetriever):
    """Query is already parsed into document, metric and fiscal column keys."""

    pool: list[dict]
    needs: list[tuple[str, str, int]]
    currency: str | None = None
    unit: str | None = None
    decisions: list[dict] = Field(default_factory=list)

    def rejection(self, r):
        candidates = [n for n in self.needs if n[0] == r["document_id"]]
        if not candidates:
            return "report"
        candidates = [n for n in candidates if n[1] == r["metric"]]
        if not candidates:
            return "metric"
        if not any(n[2] == r["year"] for n in candidates):
            return "year"
        section = CATEGORIES[r["metric"]]
        if r["statement_type"] != section and not (
            r["metric"] == "total debt" and r["statement_type"] == "notes"
        ):
            return "statement"
        if r["period_type"] != ("instant" if section == "balance" else "annual") or r["header"] != str(
            r["year"]
        ):
            return "period"
        if (
            not r["currency"]
            or r["currency"] != r.get("report_currency")
            or (self.currency and self.currency != r["currency"])
        ):
            return "currency"
        if (
            r["unit"] not in SCALES
            or (self.unit and self.unit != r["unit"])
            or (r["metric"] == "diluted EPS" and r["unit"] != "units")
        ):
            return "unit"
        if not r["page"] or number(r["raw"]) is None or str(number(r["raw"])) != r["value"]:
            return "unverified value"
        return ""

    def _get_relevant_documents(self, query, *, run_manager):
        def rank(r):
            return min(
                (id_ != r["document_id"], key != r["metric"], abs(y - r["year"]), i)
                for i, (id_, key, y) in enumerate(self.needs)
            )

        docs = []
        self.decisions.clear()
        accepted = {}
        ambiguous = set()
        for r in sorted(self.pool, key=rank):
            identity = (r["document_id"], r["metric"], r["year"])
            reason = self.rejection(r)
            if not reason and identity in accepted:
                if accepted[identity] == r:
                    reason = "duplicate"
                else:
                    reason = "conflict"
                    ambiguous.add(identity)
            self.decisions.append(
                dict(
                    key=identity,
                    page=r["page"],
                    rank=rank(r),
                    reason=reason or "matched",
                    parent=r["parent"],
                    row=r["row_index"],
                    raw=r["raw"],
                )
            )
            if not reason:
                accepted[identity] = r
        if ambiguous or set(accepted) != set(self.needs):
            return []
        for r in accepted.values():
            text = f"{r['table_title']} / {r['source_label']} / FY{r['year']} = {r['raw']} {r['currency']} {r['unit']}"
            docs.append(
                Document(
                    id=f"{r['document_id']}:{r['parent']}:{r['row_index']}:{r['year']}",
                    page_content=text,
                    metadata=dict(
                        r,
                        page_number=r["page"],
                        section_title=r["statement_type"],
                        source_file=r["source_document"],
                        content_type="cell",
                    ),
                )
            )
        return docs
