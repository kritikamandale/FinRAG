"""Isolated local test services, with no changes to real user accounts."""

import os, subprocess, threading, tempfile, time, shutil
from pathlib import Path
import uvicorn
from finrag import api, access


def main():
    with tempfile.TemporaryDirectory() as folder:
        access.ACCOUNTS = Path(folder) / "accounts"
        key = access.issue("integration")
        server = uvicorn.Server(
            uvicorn.Config(api.app, host="127.0.0.1", port=8108, log_level="error")
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with subprocess.Popen(
            [
                "node",
                "node_modules/next/dist/bin/next",
                "start",
                "-H",
                "127.0.0.1",
                "-p",
                "3108",
            ],
            cwd="frontend",
            creationflags=flags,
        ) as web:
            try:
                time.sleep(3)
                assert server.started and web.poll() is None
                completed = subprocess.run(
                    [
                        shutil.which("npm.cmd" if os.name == "nt" else "npm"),
                        "run",
                        "e2e",
                    ],
                    cwd="frontend",
                    env=dict(os.environ, FINRAG_TEST_BUILD="1", FINRAG_INTEGRATION=key),
                    check=True,
                    capture_output=True,
                    creationflags=flags,
                )
                print(
                    completed.stdout.decode("utf8", errors="replace").splitlines()[-1]
                )
            finally:
                server.should_exit = True
                web.terminate()
                thread.join(timeout=5)


if __name__ == "__main__":
    main()
