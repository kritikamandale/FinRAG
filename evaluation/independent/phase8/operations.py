"""Local-only workload and recovery experiments in a disposable upload catalog."""
import json,os,time,platform,tempfile,threading,math,statistics,psutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from importlib.metadata import version
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda
from .run import api,read,OUT
from finrag import provider
from finrag.finance import financial,calculate
from .score import grade

cases=read()
process=psutil.Process()
results=dict(os=platform.platform(),python=platform.python_version(),cores=psutil.cpu_count(),
    versions={k:version(k) for k in ["langchain-core","langchain-google-genai","onnxruntime","faiss-cpu","fastapi","pymupdf","psutil"]})
def save():
    (OUT/'operations-final.json').write_text(json.dumps(results,indent=2,default=str))
def workload(name,fn,items,workers=1):
    stop=threading.Event()
    rss=[process.memory_info().rss]
    child_rss=[0]
    def sample():
        while not stop.wait(.05):
            rss.append(process.memory_info().rss)
            if name in ("large","duplicate"):
                try:
                    child_rss.append(sum(child.memory_info().rss for child in process.children(recursive=True)))
                except psutil.Error:
                    pass
    def run(i):
        t=time.perf_counter()
        value=fn(i)
        return dict(case=i,ms=round(1000*(time.perf_counter()-t),3),result=value)
    thread=threading.Thread(target=sample,daemon=True)
    thread.start()
    start,cpu=time.perf_counter(),time.process_time()
    try:
        with ThreadPoolExecutor(workers) as pool:rows=list(pool.map(run,items))
    finally:
        stop.set()
        thread.join()
    elapsed=time.perf_counter()-start
    usage=100*(time.process_time()-cpu)/elapsed
    times=sorted(x['ms'] for x in rows)
    results[name]=dict(child_peak_MiB=round(max(child_rss)/2**20,1),wall=round(elapsed,3),workers=workers,median=statistics.median(times),
        p95=times[math.ceil(len(times)*.95)-1],peakMiB=round(max(rss+[process.memory_info().rss])/2**20,1),
        cpu_percent=round(usage/psutil.cpu_count(),2),rows=rows)
    print(name,{k:v for k,v in results[name].items() if k!="rows"},flush=True)
    save()

def ask(i,live=False,key=None):
    q=cases[i-1]
    resp=client.post("/api/ask",json=dict(report=key or q["reports"][0],compare=q["reports"][1:],question=q["question"],cloud=live))
    for part in resp.text.split("\n\n"):
        if part.startswith("event: failure"):return dict(failure=json.loads(part.split("data: ")[1]))
        if part.startswith("event: answer"):
            r=json.loads(part.split("data: ",1)[1])
            return dict(answer=True,correct=grade(q,dict(r,hits=[],context=[]))["correct"])
    return dict(status=resp.status_code,missing=True)

def upload(name):
    f=api.LIBRARY/(name+'.pdf')
    resp=client.post("/api/reports",files={"file":(f.name,f.read_bytes(),"application/pdf")})
    return dict(status=resp.status_code,**resp.json())

def recovery(tmp):
    tmp.mkdir(exist_ok=True)
    failures={}
    for label,exc in [("timeout",TimeoutError()),("unavailable",RuntimeError("503")),("quota",RuntimeError("429"))]:
        count=[]
        def fail(msg,**kw):
            count.append(1)
            raise exc
        with patch.dict(os.environ,GEMINI_MODEL="gemini-test",GEMINI_API_KEY="mock"),patch.object(provider,"client",return_value=RunnableLambda(fail)):
            failures[label]=dict(ask(1,True),calls=len(count))
    invalid=client.post("/api/reports",files={"file":("invalid.pdf",b"%PDF-not-a-document")})
    failures["invalid_pdf"]=dict(status=invalid.status_code,**invalid.json())
    for name,content in [("unreadable",b"unreadable"),("missing",None)]:
        (tmp/(name+".json")).write_text('{"title":"Fixture"}')
        (tmp/(name+".pdf")).write_bytes(b"")
        if content:(tmp/(name+".npz")).write_bytes(content)
        failures[name]=ask(1,key=name)
    def doc(name):return json.loads((api.DATA/"metadata"/(name+".json")).read_bytes())
    for kind in ["incomplete","conflict"]:
        d=doc("alphabet-2024")
        fact=next(f for f in d["facts"] if f["metric"]=="cash and cash equivalents" and f["year"]==2024)
        if kind=="incomplete":d["facts"].remove(fact)
        else:d["facts"].append(dict(fact,raw="23,465",value="23465"))
        result=financial(cases[0]["question"],[d])
        failures[kind]=dict(values=result["values"],reason=result["debug"]["reason"],
            conflict=any(x["reason"]=="conflict" for x in result["debug"]["alternatives"]))
    docs=[doc(d) for d in cases[35]["reports"]]
    docs[0]["document"]["report_currency"]="EUR"
    for fact in docs[0]["facts"]:fact["currency"]="EUR"
    outcome=financial(cases[35]["question"],docs)
    failures["currency"]=dict(values=outcome["values"],reason=outcome["debug"]["reason"],currencies=[s["currency"] for s in outcome["candidates"]])
    rows=financial(cases[26]["question"],[doc("costco-2025")])["used"]
    failures["zero_denominator"]=calculate("current ratio",[rows[0],dict(rows[1],value="0")])
    failures["equivalent_scale"]=calculate("current ratio",[rows[0],dict(rows[1],value="37108000",unit="thousands")])
    results["recovery"]=failures
    save()
    print(failures)
if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=api.DATA) as folder,patch.object(api,"UPLOADS",Path(folder)), \
        TestClient(api.app,headers={"X-Finrag":"1"},raise_server_exceptions=False) as client:
        api.access.ACCOUNTS = Path(folder) / "accounts"
        token = api.access.issue("loadtest")
        assert client.post("/api/session", json=dict(username="loadtest", key=token)).status_code == 200
        if "--recovery" in __import__('sys').argv:
            results=json.loads((OUT/"operations-final.json").read_bytes())
            recovery(Path(folder) / api.access.digest("loadtest"))
            raise SystemExit
        workload("cold",ask,[42])
        workload("embedding",lambda i:len(api.encoder().embed_query(cases[i-1]["question"])),list(range(41,61)))
        workload("repeat",ask,[42]*20)
        for label,ids in [("comparison",[32,34,36,38]),("period",[19,24,25,26])]:
            workload(label,ask,ids*3)
        mixed=[1,42,24,32,36,19,48,25]*3
        workload("single",ask,mixed)
        workload("concurrent",ask,mixed,4)
        with patch.object(api,"build",wraps=api.build) as build:
            workload("large",upload,["walmart-2024"])
            if results["large"]["rows"][0]["result"]["status"] == 201:
                workload("duplicate",upload,["walmart-2024"]*2,2)
            results["builds"]=build.call_count
            save()
        recovery(Path(folder) / api.access.digest("loadtest"))
