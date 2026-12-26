"""Compare the two shipped pipelines on one fixed report. --live uses paid quota."""
import argparse
import hashlib
import json
import os
import time
from finrag.provider import ProviderError

from dotenv import load_dotenv
from finrag.index import ROOT, Report, Encoder
from finrag.answers import gemini, evidence

SHA = "6aa0a501680c50a57e0a1a2e841b46800e1fed828a8a7889d83d8eae7953e4bb"
# Each tuple identifies a PDF page and the required evidence strings.
CASES = [
    ("lookup", "What were Berkshire Hathaway total revenues in 2024?", [(90,"371,433")]),
    ("prose", "Where is GEICO headquartered?", [(25,"Chevy Chase","Maryland")]),
    ("lookup", "What was consolidated retained earnings at December 31, 2023?", [(89,"607,350")]),
    ("compare", "Give the net cash flows from operating activities for both 2024 and 2023.", [(92,"30,592","49,196")]),
    ("lookup", "How much were insurance premiums earned in 2022 in the consolidated statement of earnings?", [(90,"74,576")]),
    ("mixed", "Give 2024 net earnings per average equivalent Class B share and explain its stated relationship to the Class A amount.", [(90,"41.27"),(90,"fifteen-hundredth")]),
    ("lookup", "What was the balance sheet value of investments in equity securities at the end of 2024?", [(88,"271,588")]),
    ("missing", "What was Berkshire Hathaway's actual total revenue for fiscal 2035?", []),
    ("compare", "Give total liabilities for December 31, 2024 and 2023 from the consolidated balance sheets.", [(89,"502,226","499,208")]),
    ("lookup", "What were 2024 sales of equity securities on the consolidated cash flow statement?", [(92,"143,359")]),
    ("prose", "Who primarily manages and settles GEICO claims?", [(25,"own claims staff")]),
    ("lookup", "How much was comprehensive income attributable to Berkshire shareholders in 2023?", [(91,"97,512")]),
    ("mixed", "Give the 2024 insurance premiums earned from the consolidated earnings statement and the location of GEICO headquarters.", [(90,"88,257"),(25,"Chevy Chase")]),
    ("compare", "How much goodwill was listed for Insurance and Other at year-end 2024 and 2023?", [(88,"56,860","57,473")]),
    ("lookup", "What were Berkshire Hathaway total assets at December 31 2024?", [(88,"1,153,881")]),
    ("prose", "What is the headquarters city and state of The Lubrizol Corporation?", [(34,"Wickliffe","Ohio")]),
    ("compare", "What were total costs and expenses for 2023 and 2022 in the consolidated earnings statement?", [(90,"321,144","266,484")]),
    ("lookup", "What was the 2022 net loss attributable to Berkshire shareholders?", [(90,"22,759")]),
    ("missing", "What was the actual closing balance of consolidated total assets on December 31, 2034?", []),
    ("mixed", "What were cash and cash equivalents under Insurance and Other at December 31, 2024, and what Treasury bill maturity cutoff does the balance sheet footnote specify?", [(88,"44,333"),(88,"three months or less")]),
]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--improved", action="store_true", help="Run only updated table retrieval in a separate cache")
    cli.add_argument("--final", action="store_true", help="Run the period-guarded pipeline on the same cases")
    args = cli.parse_args()
    load_dotenv(ROOT / ".env")
    encoder = Encoder()
    data = ROOT / "data"
    assert hashlib.sha256((data / "berkshire-2024.pdf").read_bytes()).hexdigest() == SHA
    reports = {name: Report(data / filename, encoder)
               for name, filename in [("basic","basic.npz"),("table","berkshire.npz")]}
    for name, report in reports.items():
        assert report.meta["sha256"] == SHA and report.meta["baseline"] == (name == "basic")
    encoder.encode(["warm up"])
    folder = data / ("live" if args.live else "retrieval")
    if args.improved or args.final:
        reports.pop("basic")
        folder = data / ("live-v2" if args.live else "retrieval-v2-final")
        if args.final:
            folder = data / ("live-final" if args.live else "retrieval-final")
    folder.mkdir(exist_ok=True)
    for n,(kind,q,refs) in enumerate(CASES, 1):
        for name in list(reports)[::1 if n % 2 else -1]:
            file = folder / f"{n:02}-{name}.json"
            if file.exists():
                continue
            rep = reports[name]
            start = time.perf_counter()
            hits = rep.search(q, 5)
            elapsed = time.perf_counter() - start
            records = evidence(hits, rep.meta["parents"])
            ranks = [next((i for i,r in enumerate(records.values(),1) if r["page"] == page
                           and all(s.lower() in " ".join(r["text"].lower().split()) for s in strings)), None)
                     for page,*strings in refs]
            row = dict(case=n, variant=name, category=kind, question=q, expected=refs,
                       model=os.getenv("GEMINI_MODEL"), ranks=ranks, search_ms=elapsed*1000,
                       chars=sum(len(r["text"]) for r in records.values()), records=records)
            if args.live:
                try:
                    row["answer"] = gemini(q,hits,rep.meta["parents"])
                except ProviderError as exc:
                    print(str(exc),flush=True)
                    raise SystemExit(1) from None
                row["seconds"] = time.perf_counter()-start
                if args.final:
                    time.sleep(4.2)
            file.write_text(json.dumps(row,indent=2),encoding="utf-8")
            print(n,name,ranks,row.get("answer",""),flush=True)


if __name__ == "__main__":
    main()
