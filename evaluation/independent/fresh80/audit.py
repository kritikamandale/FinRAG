"""Offline comparison and evidence check. The two sets are not paired questions."""
import csv, json, hashlib
from pathlib import Path
from .gold import pdf
from .run import read

d=Path(__file__).resolve().parent
old=d.parent/'phase9'
questions=read()
for name in ['score.py','review.py','run.py']:
    assert (old/name).read_bytes()==(d/name).read_bytes()

def summarize(mode):
    rows=[json.loads(line) for line in (d/(mode+'.jsonl')).read_bytes().splitlines()]
    grades=json.loads((d/(mode+'-grades.json')).read_bytes())
    prior=json.loads((old/(mode+'-grades.json')).read_bytes())
    assert len(questions)==len(rows)==len(grades)==80
    print(mode, 'counts')
    for category in dict.fromkeys(q['category'] for q in questions):
        subset=[g for g in grades if g["category"]==category]
        print(category,sum(g['correct'] for g in subset),len(subset))
    exceptions=[]
    total=0
    for q,g,r in zip(questions,grades,rows):
        assert q["id"]==r["id"]==g["id"]
        for s in r["sources"]:
            if not s["cited"]:continue
            total+=1
            original=" ".join(pdf(s["document"][:-4],s["page"]))
            if s.get("raw",s["text"]) not in original:exceptions.append(q["id"])
    print('provenance',total,exceptions)
    def stats(group):
        return dict(n=len(group),correct=sum(x['correct'] for x in group),
            provider_errors=sum(bool(x['error']) for x in group),
            emitted=sum(x['emitted'] for x in group),
            declined=sum(x['abstain'] for x in group))
    def sections(data):
        return {k:stats([x for x in data if k=='all' or x['group']==k])
                for k in ('financial','narrative','reliability','all')}
    return dict(prior=sections(prior),fresh=sections(grades),cited=total,unmatched=exceptions),grades,rows

if __name__=='__main__':
    summary={}
    flat=[dict(id=q["id"],category=q["category"],group=q["group"],question=q["question"],
            reports=" / ".join(q["reports"]),expected=str(q["expected"]),unit=q.get("unit",""),
            pages=" / ".join(e["document"]+" p. "+str(e["page"]) for e in q["evidence"])) for q in questions]
    for mode in ['local','gemini']:
        summary[mode],g,r=summarize(mode)
        for item,grade,row in zip(flat,g,r):
            item[mode+"_outcome"]=("provider error" if grade["error"] else "pass" if grade["correct"]
                else "false refusal" if grade["abstain"] else "unsafe answer" if grade["group"]=="reliability" else "miss")
            item[mode+"_answer"]=row["answer"]
            item[mode+"_ms"]=row["ms"]
            item[mode+"_citations"]=" / ".join(s['record_id'] for s in row["sources"] if s['cited'])
    (d/'summary.json').write_text(json.dumps(summary,indent=2))
    with (d/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]))
        w.writeheader()
        w.writerows(flat)
