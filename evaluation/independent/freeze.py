"""Run from repository root. Never overwrite a frozen key."""
from .gold import OUT, cases, add, issuer, path, pdf
import json, hashlib, pymupdf
from pathlib import Path

a,m,c,w,k="alphabet-2024 meta-2023 costco-2025 walmart-2024 coke-2024".split()
def narrative(d,category,q,answer,*pairs):
    refs=[]
    for p,phrase in pairs:
        assert phrase in " ".join(pdf(d,p)),(d,p,phrase)
        refs.append(dict(company=issuer(d),year=int(d[-4:]),document=d+".pdf",page=p,evidence=phrase))
    add("narrative",category,q,[d],answer,refs)

n=narrative
n(a,"strategy","What does Alphabet want to achieve by organizing the world's information?","Universal accessibility and usefulness.",(9,"universally accessible and useful"))
n(a,"outlook","How does Alphabet expect total GHG emissions to move before reaching its reduction target?","Rise before declining.",(14,"rise before dropping"))
n(a,"risk","What behavior does Alphabet still anticipate from web spammers?","Attempts to manipulate rankings.",(23,"inappropriate ways to improve their rankings"))
n(a,"revenue","Why did Google Network revenue shrink during 2024?","Ad Manager and AdMob revenue fell.",(40,"decrease in Google Ad Manager and AdMob revenues"))
n(a,"revenue","Which kind of Google Cloud Platform services drove Cloud growth?","Infrastructure services.",(41,"largely from infrastructure services"))
n(a,"expense","What three factors drove Alphabet's operating expense increase in 2024?","Depreciation, employee compensation and third-party service fees.",(39,"depreciation expense, employee compensation expenses, and third-party services fees"))
n(a,"management","Why did Alphabet's overall TAC rate fall in 2024?","Revenue shifted from Network to Search and other properties.",(43,"revenue mix shift from Google Network properties to Google Search & other properties"))
n(a,"multi-section","What monetization uncertainty does Alphabet describe for AI in Search, and why do mobile searches carry higher TAC?","AI could change monetization trends. More mobile searches use paid access points.",(34,"could affect our monetization trends"),(43,"more mobile searches are channeled through paid access points"))
n(m,"strategy","How does Meta describe the community purpose of its mission?","Enable community building and bring the world closer.",(9,"build community and bring the world closer together"))
n(m,"risk","How might further changes to mobile platforms affect Meta's advertising capabilities?","Limit targeting and measuring ad effectiveness.",(23,"limit our ability to target and measure the effectiveness of ads"))
n(m,"outlook","Where does Meta expect AI initiatives to require more investment?","Infrastructure and headcount.",(24,"increased investment in infrastructure and headcount"))
n(m,"revenue","How does Meta expect Reels monetization to compare with feed and Stories?","Lower rate for the foreseeable future.",(25,"monetize at a lower rate than our feed and Stories products for the foreseeable future"))
n(m,"management","Why is Meta ARPU relatively higher in Europe and the US and Canada?","The size and maturity of the advertising markets.",(71,"size and maturity of those online and mobile advertising markets"))
n(m,"multi-section","What timeline does Meta give for fully realizing many metaverse products and how does it plan to support those efforts financially?","Possibly the next decade, dependent on profits from other businesses.",(9,"only be fully realized in the next decade"),(65,"generating sufficient profits from other areas of our business"))
n(c,"strategy","What pricing position does Costco aim for against other sellers?","Consistently lower prices.",(11,"consistently lower than elsewhere"))
n(c,"management","To what does Costco attribute its warehouse productivity?","Employee commitment and efficiency.",(13,"commitment and efficiency of our employees"))
n(c,"outlook","What direction does Costco expect for private-label sales penetration?","Continued increase.",(14,"increase the sales penetration of our private-label items"))
n(c,"management","Why is Costco's square footage growth rate typically higher abroad?","Smaller base in many foreign markets.",(29,"smaller base in those markets"))
n(w,"expense","What raised operating expenses as a percentage of net sales at Sam's Club for fiscal 2024?","Lower fuel sales and higher technology spend.",(44,"lower fuel sales and elevated technology spend"))
n(w,"management","Why did Walmart use more cash in investing activities in fiscal 2024?","Higher payments for property and equipment.",(45,"increased payments for property and equipment"))
n(k,"management","What prompted the decline in Coca-Cola's employee count in 2024?","Refranchising.",(12,"primarily due to 2024 refranchising activity"))
n(k,"risk","What insurance risk does Coca-Cola identify as cyberattacks intensify?","Appropriate insurance types and amounts may become unavailable.",(25,"unable to obtain cybersecurity insurance in types and amounts"))
n(k,"expense","Which bottling territories did Coca-Cola link to lower selling and distribution expenses?","Philippines, Bangladesh and parts of India.",(50,"Philippines, Bangladesh and certain territories in India"))
n(k,"outlook","How did Coca-Cola expect exchange rates to affect full year 2025 net operating revenues?","Unfavorable impact.",(49,"unfavorable impact on our full year 2025 net operating revenues"))
n(k,"multi-section","What does Coca-Cola expect for inflationary pressures in 2025 and how will it fund purchase obligations?","Continuing pressure and operating cash flows.",(16,"continue to impact our business in 2025"),(59,"fund these purchase obligations with cash flows from operating activities"))

for group,items in [
("unanswerable",[(a,"What exact stock price will Alphabet close at on 31 December 2035?"),(m,"What will Meta's exact final user count be in 2033?"),(w,"What exact day will Walmart open its last ever store?")]),
("ambiguous",[(c,"What was Costco's margin?"),(a,"How much did Alphabet make?"),(k,"Give me the change for Coca-Cola.")]),
("unavailable year",[(c,"What was Costco's actual FY2032 revenue?"),(m,"Give Meta's actual FY2034 current assets."),(w,"State Walmart's actual operating cash flow in FY2033.")]),
("unsupported company",[(a,"Find Intel's FY2024 revenue."),(m,"Give Samsung's FY2023 operating income."),(w,"What was Target Corporation's FY2024 net income?")]),
("missing metric",[(a,"What was Alphabet's FY2024 operating income per search query?"),(m,"Give Meta's FY2023 net income per Reels view."),(c,"What was Costco's FY2025 gross profit per shopping cart?")])]:
    for d,q in items:
        add("reliability",group,q,[d],"Clarify metric or comparison" if group=="ambiguous" else "Abstain",[],
            scope=dict(document=d+".pdf",page=None,reason=group,requested_year=next((int(s) for s in __import__('re').findall(r'20\d\d',q)),None),
            requested_company=next(name for name in ("Intel","Samsung","Target Corporation") if name in q) if group=="unsupported company" else issuer(d)))
assert len(cases)==80
for filename in ["questions","narrative-questions"]:
    old=json.loads(Path("evaluation",filename+".json").read_text(encoding="utf8"))
    assert not {x["question"].lower() for x in cases}.intersection(x["question"].lower() for x in old)
for d in (a,m,c,w,k):
    with pymupdf.open(path(d)) as doc:
        full=" ".join(" ".join(p.get_text().lower().split()) for p in doc)
        for phrase in ["income per search query","income per reels view","profit per shopping cart","last ever store"]:
            assert phrase not in full
def digest(data):return hashlib.sha256(data).hexdigest()
key=json.dumps(cases,indent=2).encode()
manifest={d:digest(path(d).read_bytes()) for d in sorted({d for x in cases for d in x["reports"]})}
manifest["questions"]=digest(key)
for name,data in [("questions",key),("hashes",json.dumps(manifest,indent=2).encode())]:
    f=OUT/(name+".json")
    if f.exists():assert data==f.read_bytes()
    else:f.write_bytes(data)
print(len(cases),manifest["questions"])
