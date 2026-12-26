"""Build a human-readable evidence ledger from existing captures. No model calls."""
from .run import read,OUT
from .score import grade,trace
import json
cases=read()
runs={name:[json.loads(l) for l in (OUT/(name+".jsonl")).read_bytes().splitlines()] for name in ["local","partial"]}
lines=["# Question-level review","","Physical PDF pages are one-based. Figures below use the source scale unless converted explicitly. Provider errors count separately from abstentions. All extracts are evidence for review.",""]
for q in cases:
    i=q['id']
    lines.extend([f"## Q{i} · {q['category']}","",q["question"],"",f"Selected filings — {', '.join(q['reports'])}",""])
    if q["group"]=="financial":
        for e in q["evidence"]:
            lines.append(f"- {e['company']} FY{e['year']} · {e['metric']} · {e['raw']} {e['currency']} {e['unit']} · {e['document']} p. {e['page']} · {e['label']}")
        lines+=["",f"Reference — {trace(q)} → {', '.join(q['expected'])} {q['unit']}"]
    else:
        lines+=[f"Reference — {q['expected']}",""]
        for e in q["evidence"]:lines.append(f"- {e['document']} p. {e['page']} · {e['evidence']}")
    for mode,rows in runs.items():
        if i>len(rows):continue
        row=rows[i-1]
        assert i==row['id']
        g=grade(q,row)
        status="provider error "+str(g["error"]) if g["error"] else "pass" if g["correct"] else "fail"
        if row.get('error', [None])[0]=='PendingQuota':
            status='pending daily quota (no request sent)'
        if mode=="partial":
            mode="gemini"
        lines.extend(["",f"**{mode.title()} · {status}**",""])
        if q["supported"]:
            for key in ["hits","context","citations"]:
                part=g[key]
                ranks=[str(j) for j,v in enumerate(part['matches'],1) if v]
                lines.append(f"- {key.title()} · {part['total']} items · relevant positions {', '.join(ranks) or 'none'}")
        lines.extend(["","~~~text",row["answer"] or "(no answer)","~~~"])
        for s in row["sources"]:
            if s['cited']:lines.append(f"- {s['record_id']} · {s['document']} p. {s['page']}")
    lines.append("")
(OUT/"REVIEW.md").write_text("\n".join(lines),encoding="utf8")
