import argparse
import sys
from pathlib import Path
from zipfile import BadZipFile

from dotenv import load_dotenv

from .index import ROOT, Encoder, Report, build
from .rag_chain import ask_reports


def main():
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description="FinRAG | Ask one digital financial PDF")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("demo", "index", "ask", "chat", "search"):
        parser = commands.add_parser(name)
        if name == "index":
            parser.add_argument("pdf", type=Path)
            parser.add_argument("--baseline", action="store_true", help="Plain text only")
        if name != "demo":
            parser.add_argument("--store", type=Path, default=ROOT / "data/report.npz")
        if name in ("ask", "search"):
            parser.add_argument("question")
        if name in ("chat", "ask", "demo"):
            parser.add_argument("--gemini", action="store_true",
                                help="Send your question and excerpts to Google Gemini")
        parser.add_argument("-k", type=int, default=5)
    args = cli.parse_args()
    load_dotenv(ROOT / ".env")
    encoder = Encoder()
    if args.command == "demo":
        args.pdf, args.store = ROOT / "examples/northstar.pdf", ROOT / "data/demo.npz"
    if args.command in ("index", "demo"):
        if args.store.suffix != ".npz" or args.pdf.suffix.lower() != ".pdf":
            cli.error("Use a .pdf input and a .npz store.")
        meta = build(args.pdf, args.store, encoder, getattr(args, "baseline", False))
        print(f"{len(meta['rows'])} records, {len(meta['parents'])} structured tables.")
        for warning in meta["warnings"]:
            print(warning, file=sys.stderr)
        if not meta["parents"] and not meta["baseline"]:
            print("No supported tables detected. Check the PDF layout.", file=sys.stderr)
        if args.command == "index":
            return
    if not args.store.exists():
        cli.error("Index a PDF first or run python -m finrag demo.")
    report = Report(args.store, encoder)
    print(report.meta["source"])
    if getattr(args, "gemini", False):
        print("Gemini enabled. Questions and retrieved passages will be sent to Google.")
    while True:
        if args.command == "chat":
            q = input("Question (/quit to exit)> ").strip()
            if q in {"/quit", "/exit"}:
                return
            if not q:
                continue
        elif args.command == "demo":
            q = "What was revenue in FY 2025?"
            print(q)
        else:
            q = args.question
        if args.command == "search":
            hits = report.search(q, args.k)
            for h in hits:
                print(f"{h['id']}  p.{h['page']}  {h['score']:.3f}  {h['text']}")
        else:
            path=Path(report.meta["source"])
            title=report.data["document"]["company"] if report.data else path.stem
            print(ask_reports(q,[(path.stem,title,path,report)],args.gemini,args.k)["answer"])
        if args.command != "chat":
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
    except (OSError, ValueError, RuntimeError, BadZipFile) as exc:
        sys.exit(f"FinRAG: {exc}")
