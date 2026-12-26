"""Read-only LCEL run. Only --live calls Gemini. No harness retries."""
import hashlib,json,os,sys,time
from pathlib import Path
from unittest.mock import patch
from finrag import api,finance,narrative,provider
from finrag.retrievers import ReportRetriever,StatementRetriever

OUT=Path(__file__).resolve().parent
def read():
    for name,h in json.loads((OUT/'hashes.json').read_bytes()).items():
        path=OUT/'questions.json' if name=='questions' else api.LIBRARY/(name+'.pdf')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h
    return json.loads((OUT/'questions.json').read_bytes())

def instrument(fn,stage,row):
    def measure(*a,**kw):
        start=time.perf_counter()
        try:
            out=fn(*a,**kw)
            if stage=="retrieval":
                row['hits']=[dict(d.metadata,text=d.page_content,record_id=d.id) for d in out[:5]]
                row['context']=a[0].passages if isinstance(a[0],ReportRetriever) else row['hits']
            return out
        finally:
            row[stage+"_ms"]=round((time.perf_counter()-start)*1000,3)
    return measure

def run(live):
    filename=OUT/("gemini.jsonl" if live else "local.jsonl")
    questions=read()
    done=[json.loads(l)["id"] for l in filename.read_bytes().splitlines()] if filename.exists() else []
    assert done==list(range(1,len(done)+1))
    with filename.open("a",encoding="utf8") as log:
        for q in questions[len(done):]:
            selected=[]
            for key in q["reports"]:
                assert key in api.SOURCES
                title,path,idx=api.lookup(key)
                selected.append((key,title,path,api.report(idx)))
            row=dict(id=q['id'],hits=[],context=[],sources=[],answer="",calls=[],model=os.getenv('GEMINI_MODEL') if live else 'local')
            token=provider.usage_log.set(row['calls'])
            with patch.object(StatementRetriever,'_get_relevant_documents',instrument(StatementRetriever._get_relevant_documents,'retrieval',row)), \
                 patch.object(ReportRetriever,'_get_relevant_documents',instrument(ReportRetriever._get_relevant_documents,'retrieval',row)), \
                 patch.object(finance,'generate',instrument(provider.generate,'provider',row)), \
                 patch.object(narrative,'generate',instrument(provider.generate,'provider',row)):
                start=time.perf_counter()
                try:row.update(api.ask_reports(q["question"],selected,live))
                except Exception as e:row["error"]=[type(e).__name__,getattr(e,'code',0)]
                row['ms']=round((time.perf_counter()-start)*1000,3)
                provider.usage_log.reset(token)
            log.write(json.dumps(row,default=str)+"\n")
            log.flush()
            print(row['id'],row['ms'],row.get('error',''),flush=True)
            if live and row.get("error",[None,None])[1] in (400,401,403,404,429):break
            if live and row["calls"]:time.sleep(3.2)
if __name__=='__main__':run('--live' in sys.argv)
