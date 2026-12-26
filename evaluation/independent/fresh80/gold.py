"""Independent transcription and PDF checks. No application or retrieval imports."""
from pathlib import Path
from decimal import Decimal as D
from functools import lru_cache
import re,hashlib,json
import pymupdf

OUT=Path(__file__).resolve().parent
names={'alphabet':'Alphabet','apple':'Apple','amazon':'Amazon','meta':'Meta Platforms','tesla':'Tesla','costco':'Costco Wholesale','walmart':'Walmart','coke':'Coca-Cola','berkshire':'Berkshire Hathaway','nvidia':'NVIDIA'}
cases=[]
def path(d):return Path("data/library")/(d+".pdf")
@lru_cache
def pdf(d,n):
    with pymupdf.open(path(d)) as doc:
        return [" ".join(l.split()) for l in doc[n-1].get_text(sort=True).splitlines() if l.strip()]
def issuer(d):return names[d.split("-")[0]]
def add(group,category,q,docs,expected,refs,**extra):
    cases.append(dict(id=len(cases)+1,group=group,category=category,question=q,reports=docs,
        companies=[issuer(k) for k in docs],filing_years=[int(k[-4:]) for k in docs],
        expected=expected,evidence=refs,supported=bool(refs),**extra))

metrics=dict(cash="cash and cash equivalents",ca="current assets",cl="current liabilities",tl="total liabilities",
    eq="shareholders' equity",eps="diluted EPS",cost="cost of revenue",op="operating income",gross="gross profit",
    opex="operating expenses",inv="investing cash flow",fin="financing cash flow",cfo="operating cash flow",
    capex="capital expenditure",net="net income",rev="revenue",rd="research and development")
def cell(s):
    doc,p,metric,year,amount=s.split()
    year=int(year)
    lines=pdf(doc,int(p))
    head=" ".join(lines)[:310]
    assert "in millions" in head.lower()
    years=list(dict.fromkeys(map(int,re.findall(r'\b20[12]\d\b',head))))
    token=f"{abs(D(amount)):,}"
    if amount.startswith("-"):token=f"({token})"
    hits=[l for l in lines if token in l and len(l)<220]
    assert len(hits)==1,(s,hits)
    line=hits[0]
    values=re.findall(r"(?<![\w])\(?\d[\d,]*(?:\.\d+)?\)?",line)
    assert values[-len(years):][years.index(year)]==token,(s,line,years)
    label=line[:line.index(values[-len(years)])].rstrip(" .$")
    return dict(document=doc+".pdf",company=issuer(doc),page=int(p),metric=metrics[metric],year=year,label=label,
        evidence=line,years=years,raw=token,amount=amount,unit="units" if metric=="eps" else "millions",currency="USD")
def fact(category,q,spec,op="report"):
    refs=[cell(s) for s in spec.split(";")]
    nums=[D(r["amount"]) for r in refs]
    unit="USD "+refs[0]['unit']
    if op=="sum": nums=[sum(nums)]
    if op=="gap": nums=[abs(nums[0]-nums[1])]
    if op=="billions":nums=[nums[0]/1000];unit="USD billions"
    if op in ("ratio","margin","roe"):
        denominator=(nums[1]+nums[2])/2 if op=="roe" else nums[1]
        unit="×" if op=="ratio" else "%"
        nums=[round(nums[0]*(1 if op=="ratio" else 100)/denominator,2)]
    add("financial",category,q,list(dict.fromkeys(r["document"][:-4] for r in refs)),list(map(str,nums)),refs,operation=op,unit=unit)

for i,line in enumerate("""What did Apple report as diluted earnings per share for the fiscal year ending in September 2022?|apple-2022 32 eps 2022 6.11
What was Meta's December 2024 cash and cash equivalents balance in USD billions?|meta-2024 88 cash 2024 43889|billions
How much gross profit did Tesla record for the twelve months ended December 2025?|tesla-2025 53 gross 2025 17094
Give the cost of sales recognized by Walmart in fiscal 2022.|walmart-2022 55 cost 2022 429000
Which amount is shown for Amazon's operating expenses for the year ended December 31, 2025?|amazon-2025 48 opex 2025 636949
Find Costco's total liabilities as of its August 2022 fiscal close.|costco-2022 42 tl 2022 43519
For fiscal 2025, what did NVIDIA earn in diluted EPS?|nvidia-2025 144 eps 2025 2.94
How large was Meta Platforms' cost of revenue during 2022?|meta-2022 88 cost 2022 25249
What did Berkshire record in total revenues during 2023?|berkshire-2023 96 rev 2023 364482
What were Apple's 2024 total operating expenses, expressed in millions?|apple-2024 32 opex 2024 57467
Using the statement of cash flows, give Amazon's 2025 net cash from financing activities with its sign.|amazon-2025 47 fin 2025 9661
On Costco's September 2023 balance sheet, how much was classified as current assets?|costco-2023 43 ca 2023 35879
Find the 2023 signed investing cash flow on Berkshire Hathaway's consolidated cash flow statement.|berkshire-2023 98 inv 2023 -32663
What value appears for fiscal 2022 operating cash flow in Walmart's cash flow statement?|walmart-2022 59 cfo 2022 24181
Read the purchases of property and equipment line on Meta's 2022 cash flow statement. Keep the reported sign.|meta-2022 91 capex 2022 -31431
From NVIDIA's FY2025 balance sheet, provide the year-end total stockholders' equity.|nvidia-2025 146 eq 2025 79327
On the statement of operations, what was Apple's gross margin in dollars (millions) in fiscal 2024?|apple-2024 32 gross 2024 180683
On Tesla's 2025 cash flow statement, what was the signed amount used in investing activities?|tesla-2025 56 inv 2025 -15478
How did Apple's current liabilities compare between fiscal 2021 and 2022? Return both balances.|apple-2022 34 cl 2021 125481;apple-2022 34 cl 2022 153982
Read the FY2021 and FY2022 diluted EPS amounts from Meta's comparative columns.|meta-2022 88 eps 2021 13.77;meta-2022 88 eps 2022 8.59
Give the previous and current year figures for investing cash flow in Costco's fiscal 2023 report, including signs.|costco-2023 45 inv 2022 -3915;costco-2023 45 inv 2023 -4972
State Amazon's current liabilities at both 2024 and 2025 year ends.|amazon-2025 50 cl 2024 179431;amazon-2025 50 cl 2025 218005
I need Walmart's operating income in 2021 alongside 2022, both in millions.|walmart-2022 55 op 2021 22548;walmart-2022 55 op 2022 25942
Compare NVIDIA operating cash flow for fiscal 2024 versus fiscal 2025 using both dollar figures.|nvidia-2025 148 cfo 2024 28090;nvidia-2025 148 cfo 2025 64089
Extract both 2024 and 2025 balances of cash and cash equivalents for Tesla.|tesla-2025 52 cash 2024 16139;tesla-2025 52 cash 2025 16513
Give 2023 and 2024 signed capex for Meta as presented in the selected report.|meta-2024 92 capex 2023 -27045;meta-2024 92 capex 2024 -37256
How many times did current assets cover current liabilities at Amazon's 2025 close (current ratio)?|amazon-2025 50 ca 2025 229083;amazon-2025 50 cl 2025 218005|ratio
What was Apple's FY2022 operating margin, stated as a percentage?|apple-2022 32 op 2022 119437;apple-2022 32 rev 2022 394328|margin
Derive Meta's net margin for 2020 from its 2022 filing.|meta-2022 88 net 2020 29146;meta-2022 88 rev 2020 85965|margin
Calculate the current ratio on the last day of Walmart's fiscal 2022.|walmart-2022 57 ca 2022 81070;walmart-2022 57 cl 2022 87379|ratio
Work out Apple's FY2024 return on equity using the mean of beginning and ending equity.|apple-2024 32 net 2024 93736;apple-2024 34 eq 2024 56950;apple-2024 34 eq 2023 62146|roe
What was the fiscal 2022 cash and cash equivalents balance at each of Walmart and Costco?|walmart-2022 57 cash 2022 14760;costco-2022 42 cash 2022 10203
Report fiscal 2025 current assets for NVIDIA and Tesla individually.|nvidia-2025 146 ca 2025 80126;tesla-2025 52 ca 2025 68642
For 2024 list Apple and Meta's respective signed investing cash flows.|apple-2024 36 inv 2024 2935;meta-2024 92 inv 2024 -47150
Which amounts did Amazon and NVIDIA each disclose for FY2025 cost of revenue?|amazon-2025 48 cost 2025 356414;nvidia-2025 144 cost 2025 32639
Calculate the combined net income of Amazon and NVIDIA across their FY2025 filings.|amazon-2025 48 net 2025 77670;nvidia-2025 144 net 2025 72880|sum
Find the absolute difference in operating cash flow between Costco and Berkshire for 2023.|costco-2023 45 cfo 2023 11068;berkshire-2023 98 cfo 2023 49196|gap
For 2022 what were the combined current assets of Apple, Meta and Costco?|apple-2022 34 ca 2022 135405;meta-2022 87 ca 2022 59549;costco-2022 42 ca 2022 32696|sum
Calculate the absolute gap in total liabilities at fiscal year end 2025 for Tesla versus NVIDIA.|tesla-2025 52 tl 2025 54941;nvidia-2025 146 tl 2025 32274|gap
Combine the two 2022 financing cash flows for Apple and Walmart in one signed sum. What is the combined amount?|apple-2022 36 fin 2022 -110749;walmart-2022 59 fin 2022 -22828|sum""".splitlines()):
    cat=next(c for end,c in [(10,"direct"),(18,"statement"),(26,"year comparison"),(31,"ratio"),(35,"cross company"),(40,"multi document")] if i<end)
    fact(cat,*line.split("|"))
assert len(cases)==40
