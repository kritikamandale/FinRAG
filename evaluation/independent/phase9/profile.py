"""Run once per implementation on the same full PDF. No production index writes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, time, shutil,sys,hashlib
import numpy as np
from finrag import ingest_worker as worker
from finrag.index import ROOT
from finrag import index
OUT=Path(__file__).parent
name=sys.argv[1]
pdf=ROOT/'data/library/walmart-2024.pdf'
start=time.perf_counter
stats={}
def timed(f,key):
    def wrapper(*args,**kwargs):
        before=start()
        result=f(*args,**kwargs)
        stats[key]=stats.get(key,0)+start()-before
        return result
    return wrapper
index.extract=timed(index.extract,'extract')
worker.UploadEncoder.embed_documents=timed(worker.UploadEncoder.embed_documents,'embed')
with TemporaryDirectory(dir=ROOT/'data') as tmp:
    folder=Path(tmp)
    key=hashlib.sha256(pdf.read_bytes()).hexdigest()
    shutil.copyfile(pdf,folder/(key+'.pdf'))
    def serial(folder, key):
        source=folder/(key+'.pdf')
        with worker.pymupdf.open(source) as doc:
            assert not doc.needs_pass and 1 <= len(doc) <= 250
            pages=len(doc)
        data=index.build(source,folder/(key+'.npz'),worker.UploadEncoder())
        info=dict(pages=pages,chunks=len(data['rows']),tables=len(data['parents']),
                  tableRows=sum(r['kind']=='row' for r in data['rows']))
        (folder/'stats.json').write_text(json.dumps(info))
    timed(serial if name.startswith('before') else worker.main,'total')(folder,key)
    with np.load(folder/(key+'.npz'),allow_pickle=False) as a:
        meta=json.loads(str(a['metadata']))
        stats['sha256']=key
        stats['record_digest']=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
        stats.update(json.loads((folder/'stats.json').read_bytes()))
        v=a['vectors']
        if name=="before":
            np.save(OUT/'before_vectors.npy',v)
        else:
            ref=np.load(OUT/'before_vectors.npy')
            sims=(ref*v).sum(axis=1)
            stats.update(min_similarity=float(sims.min()),mean_similarity=float(sims.mean()))
            assert stats['record_digest']==json.loads((OUT/'before.json').read_bytes())['record_digest']
    print(stats)
    (OUT/(name+'.json')).write_text(json.dumps(stats,indent=2))
