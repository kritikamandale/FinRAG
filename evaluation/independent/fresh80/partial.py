"""After a quota stop, run remaining LCEL requests up to the provider boundary.
Never supply a model response or append simulated calls to the live capture.
"""
from . import run,score
import json,csv
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

def unavailable(*args,**kwargs):
    raise PendingQuota()

class PendingQuota(Exception):
    pass

if __name__=='__main__':
    d=run.OUT
    q=run.read()
    live=(d/'gemini.jsonl').read_bytes()
    n=len(live.splitlines())
    assert n<80
    with TemporaryDirectory(dir=d) as tmp:
        with patch.object(run,'OUT',Path(tmp)), patch.object(run,'read',return_value=q), patch.object(run.provider,'generate',unavailable):
            (Path(tmp)/'gemini.jsonl').write_bytes(live)
            run.run(True)
        data=(Path(tmp)/'gemini.jsonl').read_bytes()
        (d/'partial.jsonl').write_bytes(data)
    score.score('partial')
    grades=json.loads((d/'partial-grades.json').read_bytes())
    local=json.loads((d/'local-grades.json').read_bytes())
    rows=[json.loads(l) for l in data.splitlines()]
    with (d/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','category','question','reference','unit','local_pass','Gemini_status','Gemini_answer'])
        for case,r,g,l in zip(q,rows,grades,local,strict=True):
            status=(g['error'][0] if g['error'] else 'pass' if g['correct'] else 'miss')
            w.writerow([case['id'],case['category'],case['question'],case['expected'],case.get('unit',''),l['correct'],status,r['answer']])
    for group in [grades[:40],grades[40:65],grades[65:],grades]:
        print('correct, pending, errors, local matched subset correct',sum(g['correct'] for g in group),
              [g['id'] for g in group if g['error'] and g['error'][0]=='PendingQuota'],
              [g['id'] for g in group if g['error'] and g['error'][0]!='PendingQuota'],
              sum(local[g['id']-1]['correct'] for g in group if not g['error']))
