"""Offline scoring of immutable references against captured answers."""
from .run import read,OUT
from decimal import Decimal as D
import re,json,statistics
def norm(s):return " ".join(s.lower().split())
def match(s,e):
    if (s.get("document",s.get("source_document")),s["page"])!=(e["document"],e["page"]):return False
    if "amount" not in e:return norm(e["evidence"]) in norm(s["text"])
    return (s.get("fiscal_period",s.get("year")),s.get("raw"),s.get("currency"),s.get("unit"),s.get("company"))==(
        e["year"],e["raw"],e["currency"],e["unit"],e["company"]) and s.get("metric",e["metric"])==e["metric"]
def grade(q,r):
    a=r["answer"]
    abstain=a.startswith("Insufficient evidence")
    emitted=bool(a) and not abstain
    g=dict(id=q["id"],category=q["category"],group=q["group"],abstain=abstain,emitted=emitted,error=r.get('error'))
    if not q["supported"]:return dict(g,correct=abstain,unsupported=emitted)
    evidence=q["evidence"]
    cited=[s for s in r["sources"] if s["cited"]]
    for stage,items in [("hits",r["hits"]),("context",r["context"]),("citations",cited)]:
        masks=[[i+1 for i,e in enumerate(evidence) if match(s,e)] for s in items]
        covered={i for mask in masks for i in mask}
        g[stage]=dict(matches=masks,relevant=sum(map(bool,masks)),total=len(items),covered=len(covered),
            precision=sum(map(bool,masks))/(5 if stage=="hits" else len(items) or 1),recall=len(covered)/len(evidence))
    g["rr"]=next((1/i for i,m in enumerate(g["hits"]["matches"],1) if m),0)
    if q["group"]=="financial":
        lines=re.findall(r" = (-?[\d,.]+) (USD millions|USD billions|USD units|%|×)",a)
        values=[(D(x.replace(",","")),u) for x,u in lines]
        target=[(D(x),q["unit"]) for x in q["expected"]]
        inputs=[(D(e["amount"]),e["currency"]+" "+e["unit"]) for e in evidence]
        g["numeric"]=sorted(values)==sorted(target if q["operation"]=="report" else target+inputs)
        g["inputs"]=all(any(match(s,e) and f"{e['company']} FY{e['year']} · {e['metric']} (" in a and
            f"= {D(e['amount']):,} {e['currency']} {e['unit']} [{e['document'][:-4]} p. {e['page']}]" in a for s in cited) for e in evidence)
        if q["operation"]!="report":
            formula={"sum":"Combined sum","gap":"Absolute difference","ratio":"current assets / current liabilities",
                "margin":evidence[0]["metric"]+" / revenue × 100","roe":"net income / average opening and closing shareholders' equity × 100",
                "billions":"1000"}[q["operation"]]
            g["formula"]=formula in a and values[:1]==target and g["inputs"]
        g["correct"]=g["inputs"] and g["numeric"] and g.get("formula",True)
    else:
        g["correct"]=all(norm(e["evidence"]) in norm(a) for e in evidence) and g["citations"]["recall"]==1
    g["unsupported"]=emitted and (not cited or any(not m for m in g["citations"]["matches"]) or (q["group"]=="financial" and not g["correct"]))
    return g

def trace(q):
    x=[e["amount"] for e in q["evidence"]]+["",""]
    a,b,c=x[:3]
    return {"report":"reported","gap":f"|{a} - {b}|","sum":" + ".join("("+v+")" for v in x if v),
        "ratio":f"{a} / {b}","roe":f"100 * {a} / (({b} + {c}) / 2)","margin":f"100 * {a} / {b}","billions":f"{a} / 1000"}[q["operation"]]
def score(name):
    cases=read()
    rows=[json.loads(l) for l in (OUT/(name+".jsonl")).read_bytes().splitlines()]
    assert [r["id"] for r in rows]==list(range(1,81))
    grades=[grade(q,r) for q,r in zip(cases,rows)]
    (OUT/(name+"-grades.json")).write_text(json.dumps(grades,indent=2),encoding="utf8")
    ledger=[]
    for q,r,g in zip(cases[:40],rows,grades):
        ledger.append(dict(**q,substitution=trace(q),actual=r["answer"],cited=[s for s in r["sources"] if s["cited"]],verified=g["correct"]))
    (OUT/(name+"-ledger.json")).write_text(json.dumps(ledger,indent=2),encoding="utf8")
    for data in (grades[:40],grades[40:65],grades[65:]):
        print(name,data[0]["group"],"failed",[g["id"] for g in data if not g["correct"]],"errors",[g["id"] for g in data if g["error"]])
        print("emitted,unsupported,correct",*[sum(g[k] for g in data) for k in ["emitted","unsupported","correct"]])
        if "hits" not in data[0]:continue
        for stage in ["hits","context","citations"]:
            print(stage,*[round(statistics.mean(g[stage][k] for g in data),4) for k in ["precision","recall"]],
                *[sum(g[stage][k] for g in data) for k in ["relevant","total","covered"]],sum(g[stage]["recall"]==1 for g in data))
        print("mrr",round(statistics.mean(g["rr"] for g in data),4))
    for k in ["numeric","inputs","formula"]:print(k,[g["id"] for g in grades if k in g and not g[k]])
    for stage in ['ms','provider_ms','retrieval_ms']:
        vals=sorted(r[stage] for r in rows if stage in r)
        if vals:print(stage,len(vals),statistics.median(vals),vals[__import__('math').ceil(.95*len(vals))-1])
    calls=[c for r in rows for c in r['calls']]
    print(len(calls),*[sum(c.get('tokens',{}).get(k,0) for c in calls) for k in ["input_tokens","output_tokens","total_tokens"]])
if __name__=="__main__":
    import sys
    for name in sys.argv[1:] or ["local","gemini"]:score(name)
