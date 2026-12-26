"""Resume the live runner and report only quota type and requested backoff on provider errors."""
import re
from . import run
from unittest.mock import patch
from langchain_core.runnables import RunnableLambda
real=run.provider.client

class Diagnostic:
    def __init__(self,*args):
        self.client=real(*args)
    def bind(self,**kwargs):
        chat=self.client.bind(**kwargs)
        def invoke(msg):
            try:return chat.invoke(msg)
            except Exception as exc:
                text=str(exc)+" "+str(exc.__cause__)
                print("Quota units",re.findall(r"(?i)perday|perminute|per day|per minute|daily|minute limit|retry in [0-9.]+s",text)[:6],flush=True)
                raise
        return RunnableLambda(invoke)

if __name__=="__main__":
    with patch.object(run.provider,"client",Diagnostic):
        run.run(True)
