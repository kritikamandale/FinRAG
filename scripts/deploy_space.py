"""Create or update the FinRAG Space on Hugging Face's free ZeroGPU tier, then test it live.

    python -m scripts.deploy_space --visibility private|public [--name finrag] [--gemini]
    python -m scripts.deploy_space --check KEY_FILE [--name finrag] [--restart]

Sign in first with `hf auth login`, or set HF_TOKEN. The token and all secrets stay out of the output.
Only the free hardware is ever requested. The run stops if the Space reports any other hardware.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import dotenv_values
from huggingface_hub import HfApi, get_token
from huggingface_hub.errors import HfHubHTTPError, RepositoryNotFoundError

from finrag import access
from finrag.paints import ROOT

FREE = "zero-a10g"  # Hugging Face's name for ZeroGPU, whatever card is behind it.
OUT = ROOT / "dist" / "finrag"
FAILED = ("BUILD_ERROR", "CONFIG_ERROR", "RUNTIME_ERROR", "NO_APP_FILE", "PAUSED", "STOPPED")


def hardware_is_free(runtime):
    used = {str(getattr(h, "value", h)) for h in (runtime.hardware, runtime.requested_hardware) if h}
    if used - {FREE}:
        raise SystemExit(f"Stopped. The Space uses {', '.join(used)}, not the free {FREE}.")


def wait(api, repo, minutes=25):
    """Follow the build until the app runs. A failure prints the end of the matching log."""
    seen, end = None, time.monotonic() + minutes * 60
    while time.monotonic() < end:
        runtime = api.get_space_runtime(repo)
        hardware_is_free(runtime)
        stage = str(getattr(runtime.stage, "value", runtime.stage))
        if stage != seen:
            print(time.strftime("%H:%M:%S"), stage, flush=True)
            seen = stage
        if stage == "RUNNING":
            return
        if stage in FAILED:
            for build in (True, False):
                lines = list(api.fetch_space_logs(repo, build=build))[-40:]
                print("--- build log" if build else "--- run log", *lines, sep="\n")
            raise SystemExit(f"The Space stopped with {stage}.")
        time.sleep(10)
    raise SystemExit("The Space did not start in time.")


def call(url, key=None, body=None, private=False, extra=None):
    headers = {"Content-Type": "application/json", **(extra or {})}
    if private:  # Hugging Face reads this header for private Spaces. FinRAG's key has its own.
        headers["Authorization"] = f"Bearer {get_token()}"
    if key:
        headers["X-API-Key"] = key
    request = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    try:
        data = json.loads(raw)
    except ValueError:
        data = {}
    return status, data, round((time.perf_counter() - started) * 1000)


def check(site, key, private):
    """The live acceptance test. Each line is one requirement."""
    results = []

    def note(name, good, detail=""):
        results.append(good)
        print("PASS" if good else "FAIL", name, detail, flush=True)

    ask = lambda text, context=None: call(  # noqa: E731
        site + "/api/query", key, dict(question=text, **({"context": context} if context else {})), private
    )
    status, _, ms = call(site + "/health", private=private)
    note("health", status == 200, f"{ms} ms")
    status, data, _ = call(site + "/ready", private=private)
    note("ready with 35 reports", status == 200 and data.get("reports") == 35, str(data))
    note("documentation", call(site + "/docs", private=private)[0] == 200)
    question = dict(question="Asian Paints revenue FY2026")
    note("no key is refused", call(site + "/api/query", body=question, private=private)[0] in (401, 403))
    note("wrong key is refused", call(site + "/api/query", "wrong", question, private)[0] == 401)
    status, first, ms = ask("Asian Paints consolidated EBITDA growth FY2025")
    figure = (first.get("figures") or [{}])[0]
    note("figure", status == 200 and figure.get("value", "").startswith("-24.3816"), f"{figure.get('value', '')[:9]} % in {ms} ms")
    note("page citation", {c["page"] for c in figure.get("citations", [])} == {223})
    _, second, _ = ask("And what about FY2026?", first.get("context"))
    note("follow-up", [(f["report"], f["metric"], f["value"][:7]) for f in second.get("figures", [])] == [("asian-2026", "EBITDA growth", "16.8533")])
    _, passage, ms = ask("How did Asian Paints improve margins through emulsion manufacturing in FY2023?")
    pages = [c["page"] for c in passage.get("citations", [])]
    note("commentary with the right page", passage.get("kind") == "passage" and 34 in pages, f"pages {pages} in {ms} ms")
    _, false, _ = ask("Why did Berger acquire a cement plant in FY2025?")
    note("false premise is refused", false.get("status") == "abstained")
    note("web page", call(site + "/", private=private)[0] == 200)
    status, visitor, _ = call(site + "/api/guest", body=question, private=private, extra={"X-Finrag": "1"})
    note("a visitor without a key gets an answer", status == 200 and bool(visitor.get("figures")))
    _, refused, _ = ask("Asian Paints revenue FY2031")
    note("unsupported question is refused", refused.get("status") == "abstained" and not refused.get("figures"))
    if not all(results):
        raise SystemExit("The live check failed.")
    print(f"All {len(results)} live checks passed.")


def deploy(api, repo, visibility, gemini):
    if not (OUT / "app.py").is_file():
        raise SystemExit("Run python -m scripts.bundle first.")
    accounts = access.export().strip()
    if not accounts:
        raise SystemExit("Create an account first: python -m finrag.access yourname")
    try:
        hardware_is_free(api.get_space_runtime(repo))
        print("Updating", repo)
        if api.space_info(repo).private != (visibility == "private"):
            raise SystemExit("The Space exists with another visibility. Change it in its settings first.")
    except RepositoryNotFoundError:
        try:
            api.create_repo(repo, repo_type="space", space_sdk="gradio", space_hardware=FREE, private=visibility == "private")
        except HfHubHTTPError as error:
            raise SystemExit(
                f"Hugging Face refused to create the Space ({error.response.status_code}). Free accounts need a verified "
                "email, an age of 30 days and fewer than two ZeroGPU Spaces. Nothing was charged.\n"
                f"{error.server_message or ''}"
            ) from None
        print("Created", repo, "on", FREE)
    api.add_space_secret(repo, "FINRAG_ACCOUNTS", accounts)
    settings = dotenv_values(ROOT / ".env") if gemini else {}
    if gemini:
        if not settings.get("GEMINI_API_KEY") or not settings.get("GEMINI_MODEL"):
            raise SystemExit("GEMINI_API_KEY and GEMINI_MODEL are missing in .env.")
        api.add_space_secret(repo, "GEMINI_API_KEY", settings["GEMINI_API_KEY"])
        api.add_space_variable(repo, "GEMINI_MODEL", settings["GEMINI_MODEL"])
    print("Secrets stored. Uploading", OUT)
    api.upload_folder(repo_id=repo, repo_type="space", folder_path=OUT, delete_patterns="*", commit_message="Deploy FinRAG")
    time.sleep(15)  # The runtime needs a moment to notice the new files.
    wait(api, repo)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="finrag")
    parser.add_argument("--visibility", choices=("private", "public"))
    parser.add_argument("--gemini", action="store_true", help="store the Gemini key from .env as a Space secret")
    parser.add_argument("--check", type=Path, metavar="KEY_FILE", help="test the live Space with the login key in this file")
    parser.add_argument("--restart", action="store_true", help="with --check, restart the Space and test it again")
    args = parser.parse_args()
    if not get_token():
        raise SystemExit("Not signed in to Hugging Face. Run: hf auth login")
    api = HfApi()
    me = api.whoami()
    repo = f"{me['name']}/{args.name}"
    if args.check:
        key = args.check.read_text(encoding="utf8").strip()
        space = api.space_info(repo)
        site, private = space.host.rstrip("/"), bool(space.private)
        print(site)
        wait(api, repo)
        check(site, key, private)
        if args.restart:
            print("Restarting")
            api.restart_space(repo)
            time.sleep(15)
            wait(api, repo)
            check(site, key, private)
        return
    if not args.visibility:
        parser.error("choose --visibility private or public")
    deploy(api, repo, args.visibility, args.gemini)


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    sys.exit(main())
