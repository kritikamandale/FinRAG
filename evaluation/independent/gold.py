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

for q,s in [
("How much cash and cash equivalents did Alphabet hold at the 2024 close?","alphabet-2024 57 cash 2024 23466"),
("What did META disclose as diluted EPS in FY23?","meta-2023 92 eps 2023 14.87"),
("Costco FY25: where did total liabilities finish?","costco-2025 43 tl 2025 47935"),
("How large was TSLA's gross profit for fiscal 2024?","tesla-2024 52 gross 2024 17450"),
("Give the closing current assets of WMT for January 2024.","walmart-2024 56 ca 2024 76877"),
("What did NVDA spend on operating expenses in fiscal 2024?","nvidia-2024 150 opex 2024 11329"),
("Find AMZN's cost of sales for 2023.","amazon-2023 50 cost 2023 304739"),
("How much did AAPL book as operating income in 2023?","apple-2023 31 op 2023 114301"),
("What was the amount of KO's current liabilities at the end of 2024?","coke-2024 66 cl 2024 25249")]:
    fact("direct",q,s)
fact("direct","State Alphabet's 2024 total liabilities in billions of US dollars.","alphabet-2024 57 tl 2024 125172","billions")

for q,s in [
("Read the 2025 investing cash flow from Berkshire's consolidated statement of cash flows, keeping the sign.","berkshire-2025 96 inv 2025 -44487"),
("On the cash flow statement, what was Apple's signed investing cash flow for 2023?","apple-2023 35 inv 2023 3705"),
("In Meta's cash flow statement, how much was used for financing activities during 2023? Return a signed amount.","meta-2023 95 fin 2023 -19500"),
("On Tesla's balance sheet find stockholders' equity at December 2024.","tesla-2024 51 eq 2024 72913"),
("From NVIDIA's balance sheet give shareholders' equity for fiscal 2024.","nvidia-2024 152 eq 2024 42978"),
("In Amazon's statement of operations what was the 2023 total for operating expenses?","amazon-2023 50 opex 2023 537933"),
("On Alphabet's income statement what cost of revenue corresponds to 2024?","alphabet-2024 58 cost 2024 146306"),
("What was the signed capex entry in Walmart's FY2024 cash flow statement?","walmart-2024 58 capex 2024 -20606")]:
    fact("statement",q,s)
for q,s in [
("Give NVIDIA's current liabilities for fiscal 2023 and 2024 side by side.","nvidia-2024 152 cl 2023 6563;nvidia-2024 152 cl 2024 10631"),
("List Tesla's operating expenses for 2023 then 2024.","tesla-2024 52 opex 2023 8769;tesla-2024 52 opex 2024 10374"),
("For 2022 and 2023 respectively, what were Apple's total liabilities?","apple-2023 33 tl 2022 302083;apple-2023 33 tl 2023 290437"),
("What did Coca-Cola report for investing cash flow in 2023 and in 2024, preserving the signs?","coke-2024 67 inv 2023 -3349;coke-2024 67 inv 2024 2524"),
("Show the pair of Meta operating income figures for 2022 and 2023 in chronological order.","meta-2023 92 op 2022 28944;meta-2023 92 op 2023 46751"),
("Show Alphabet's FY2023 and FY2024 capital expenditures as signed cash movements.","alphabet-2024 61 capex 2023 -32251;alphabet-2024 61 capex 2024 -52535"),
("What cash and cash equivalents did Walmart carry at the 2024 and 2025 year ends?","walmart-2024 56 cash 2024 9867;walmart-2025 55 cash 2025 9037"),
("Give AMZN's current assets as of 2022 and 2023, both figures.","amazon-2022 50 ca 2022 146791;amazon-2023 52 ca 2023 172351")]:
    fact("year comparison",q,s)
for q,s,op in [
("Compute Costco's current ratio for FY2025 to two decimals.","costco-2025 43 ca 2025 38380;costco-2025 43 cl 2025 37108","ratio"),
("What net profit margin did Meta earn in 2021 as presented in this filing?","meta-2023 92 net 2021 39370;meta-2023 92 rev 2021 117929","margin"),
("Calculate AMZN's 2021 operating margin from its comparative figures.","amazon-2023 50 op 2021 24879;amazon-2023 50 rev 2021 469822","margin"),
("For fiscal 2021 compute Apple's gross profit margin.","apple-2023 31 gross 2021 152836;apple-2023 31 rev 2021 365817","margin"),
("What is Meta's 2023 ROE using average book equity?","meta-2023 92 net 2023 39098;meta-2023 91 eq 2023 153168;meta-2023 91 eq 2022 125713","roe")]:
    fact("ratio",q,s,op)
for q,s in [
("List 2024 current liabilities separately for Alphabet and Tesla.","alphabet-2024 57 cl 2024 89122;tesla-2024 51 cl 2024 28821"),
("How much did Walmart and NVIDIA each report as cost of revenue in fiscal 2024?","walmart-2024 54 cost 2024 490142;nvidia-2024 150 cost 2024 16621"),
("For 2023 show cash and cash equivalents separately for Apple and Amazon.","apple-2023 33 cash 2023 29965;amazon-2023 52 cash 2023 73387"),
("List the FY2023 closing total liabilities for Alphabet and Meta.","alphabet-2023 52 tl 2023 119013;meta-2023 91 tl 2023 76455")]:
    fact("cross company",q,s)
for q,s,op in [
("Find the combined 2024 current assets of Coca-Cola and Tesla.","coke-2024 66 ca 2024 25997;tesla-2024 51 ca 2024 58360","sum"),
("What is the absolute gap between Meta and Apple in FY2023 operating cash flow?","meta-2023 95 cfo 2023 71113;apple-2023 35 cfo 2023 110543","gap"),
("Sum the combined total liabilities for NVIDIA, Tesla and Costco for FY2024.","nvidia-2024 152 tl 2024 22750;tesla-2024 51 tl 2024 48390;costco-2024 44 tl 2024 46209","sum"),
("What is the absolute difference in shareholders' equity between Alphabet and Tesla in FY2023?","alphabet-2023 52 eq 2023 283379;tesla-2023 50 eq 2023 62634","gap"),
("What is the combined signed financing cash flow of Tesla and Coca-Cola for 2024?","tesla-2024 55 fin 2024 3853;coke-2024 67 fin 2024 -6910","sum")]:
    fact("multi document",q,s,op)
