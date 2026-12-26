"""Offline paired comparison. Requires identical gold, source manifest, runner and grader."""
import csv
import json
from pathlib import Path
from ..gold import pdf

out=Path(__file__).resolve().parent
for name in ["questions.json","hashes.json","run.py","score.py","review.py"]:
    assert (out/name).read_bytes()==(out.parent/"phase8"/name).read_bytes(), name
cases=json.loads((out/"questions.json").read_bytes())
def status(g):
    if g['error']:return "error "+str(g['error'][1])
    if g['correct']:return "correct"
    return "abstained" if g["abstain"] else "miss"

pairs=[]
for mode in ("local","gemini"):
    old,new=[json.loads((p/(mode+"-grades.json")).read_bytes()) for p in (out.parent/"phase8",out)]
    captured=[json.loads(l) for l in (out/(mode+".jsonl")).read_bytes().splitlines()]
    counts=[0,0]
    mismatches=[]
    for q,a,b,r in zip(cases,old,new,captured,strict=True):
        assert q["id"]==a["id"]==b["id"]==r["id"]
        row=dict(mode=mode,id=q["id"],group=q["group"],question=q["question"],before=status(a),after=status(b),
                 delta=int(b["correct"])-int(a["correct"]))
        for k in ("hits","context","citations"):
            for field in ("precision","recall"):
                for stage,g in (("before",a),("after",b)):
                    row[f"{stage}_{k}_{field}"]=g.get(k,{}).get(field)
        pairs.append(row)
        for s in r["sources"]:
            if not s["cited"]:continue
            lines=pdf(s["document"][:-4],s["page"])
            counts[0]+=1
            if "raw" in s:
                found=any(s["raw"] in line for line in lines)
            else:
                found=s["text"] in " ".join(lines) and s["text"] in r["answer"]
            if found:counts[1]+=1
            else:mismatches.append(q["id"])
    print(mode,"citations, raw matches",counts,"exceptions",mismatches)
    for g in old,new:
        print("correct",sum(x["correct"] for x in g),"no provider error in either run",
              sum(x["correct"] for x,a,b in zip(g,old,new) if not (a["error"] or b["error"])))
with (out/"comparison.csv").open("w",newline="",encoding="utf-8-sig") as handle:
    writer=csv.DictWriter(handle,fieldnames=list(pairs[0]))
    writer.writeheader()
    writer.writerows(pairs)
