"""Run after a FINRAG_TEST_BUILD=1 Next build. No credential file persists."""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import uvicorn
from finrag import access,api

def check_port(port):
    with socket.socket() as probe:
        probe.settimeout(.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0

def main():
    web = api.ROOT / "frontend"
    env = dict(os.environ, FINRAG_TEST_BUILD="1")
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        env.pop(k,None)
    if any(check_port(p) for p in [8108,3108]):
        raise RuntimeError("Test ports are occupied.")
    with tempfile.TemporaryDirectory(dir=api.DATA) as directory:
        access.ACCOUNTS = Path(directory)/"accounts"
        api.UPLOADS = Path(directory)/"uploads"
        key = access.issue("browsercheck")
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=8108, log_level="warning"))
        thread = threading.Thread(target=server.run,daemon=True)
        thread.start()
        node = subprocess.Popen(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3108"],
                                cwd=web,env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            for _ in range(100):
                if server.started and check_port(3108):
                    break
                time.sleep(.25)
            else:
                raise RuntimeError("Could not start isolated servers")
            subprocess.run(["node","node_modules/@playwright/test/cli.js","test","--workers=1"],
                           cwd=web,env=dict(env, FINRAG_E2E_KEY=key),check=True)
        finally:
            node.terminate()
            node.wait(timeout=10)
            server.should_exit=True
            thread.join(timeout=5)

if __name__=="__main__":
    main()
