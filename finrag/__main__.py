import argparse
import json

from dotenv import load_dotenv

from .research import ROOT, URLS, ask

if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Indian paints financial research")
    parser.add_argument("question")
    parser.add_argument(
        "--reports", nargs="+", choices=sorted(URLS), default=["asian-2026"]
    )
    parser.add_argument("--gemini", action="store_true")
    args = parser.parse_args()
    print(json.dumps(ask(args.question, args.reports, args.gemini), indent=2))
