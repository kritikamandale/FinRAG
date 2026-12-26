"""Local-only workload and recovery experiments in a disposable upload catalog."""
import json,os,time,platform,tempfile,threading,math,statistics,psutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from importlib.metadata import version
from fastapi.testclient import TestClient
from .run import api,OUT
from finrag import provider
from finrag.finance import financial,calculate
from .score import grade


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

def upload(name):
    f=api.LIBRARY/(name+'.pdf')
    resp=client.post("/api/reports",files={"file":(f.name,f.read_bytes(),"application/pdf")})
    return dict(status=resp.status_code,**resp.json())

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=api.DATA) as folder,patch.object(api,"UPLOADS",Path(folder)), \
        TestClient(api.app,headers={"X-Finrag":"1"},raise_server_exceptions=False) as client:
        api.access.ACCOUNTS = Path(folder) / "accounts"
        token = api.access.issue("loadtest")
        assert client.post("/api/session", json=dict(username="loadtest", key=token)).status_code == 200
        with patch.object(api,"build",wraps=api.build) as build:
            workload("large",upload,["walmart-2024"])
            if results["large"]["rows"][0]["result"]["status"] == 201:
                workload("duplicate",upload,["walmart-2024"]*2,2)
            results["builds"]=build.call_count
            save()
