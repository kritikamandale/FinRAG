"""Inventory, baseline digests and aggregate hygiene checks. No values from .env are printed."""
import json,hashlib,re
from pathlib import Path
from finrag import api
from .run import OUT,read
from .gold import pdf

root=api.ROOT
public={d['document_id']:d['sha256'] for d in json.loads((root/'evaluation/expanded-library.json').read_bytes())}
indexes=json.loads((api.DATA/'lc-before.json').read_bytes())
stats=[]
for row in api.catalog():
    key,company,path,idx=row
    if key not in api.SOURCES and key!="berkshire":continue
    assert hashlib.sha256(path.read_bytes()).hexdigest()==public[path.stem]
    assert hashlib.sha256(idx.read_bytes()).hexdigest()==indexes[str(idx.relative_to(root))]
    stats.append(api.summary(*row))
assert len(stats)==len(public)==len(indexes)==len(set(public.values()))==30
print(len({s['name'] for s in stats}),len(stats),{k:sum(s[k] for s in stats) for k in ['pages','chunks','tableRows','tables']})
scan=[]
for directory in ["finrag","frontend/app","frontend/components","scripts","tests","evaluation","frontend/e2e"]:
    scan.extend((root/directory).rglob("*"))
scan+=list(root.glob("*"))+list((root/"frontend").glob("*"))
files=[p for p in scan if p.is_file() and (p.suffix in {".tsx",".ts",".js",".mjs",".md",".py",".json",".jsonl",".ps1",".html",".css"} or p.name==".env.example")]
pattern=re.compile(rb'AIza[\w-]{35}|sk-[a-zA-Z0-9_-]{32,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----')
print("scanned",len(files),"possible key files",sum(bool(pattern.search(p.read_bytes())) for p in files))
questions=read()
for name in ["local","gemini"]:
    rows=[json.loads(l) for l in (OUT/(name+".jsonl")).read_bytes().splitlines()]
    exceptions=[]
    count=0
    for q,r in zip(questions,rows):
        for s in r["sources"]:
            if not s["cited"]:continue
            lines=pdf(s["document"][:-4],s["page"])
            count+=1
            if "raw" in s:
                if not any(s["raw"] in line for line in lines):exceptions.append(q["id"])
            elif s["text"] not in " ".join(lines) or s["text"] not in r["answer"]:exceptions.append(q["id"])
    print(name,len(rows),count,"source checks exceptions",exceptions)
