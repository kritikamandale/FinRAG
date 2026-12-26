from .gold import *
for line in """apple-2022|revenue|Which iPad line accounted for the decline in FY2022 tablet sales?|Lower iPad Pro sales.|24 lower net sales of iPad Pro
apple-2022|management|What exchange-rate movement held back Japan net sales in fiscal 2022?|The yen weakened against the US dollar.|25 weakness of the yen relative to the U.S.
apple-2022|risk|Which two positions expose Apple to interest rate movements?|The investment portfolio and outstanding debt.|29 investment portfolio and outstanding debt
apple-2022|multi-section|Which two products lifted Wearables, Home and Accessories sales in 2022 and what basis does Apple use to manage its business?|Apple Watch and AirPods, with geographic management.|24 higher net sales of Apple Watch and AirPods|25 manages its business primarily on a geographic basis
meta-2024|management|Why doesn't Meta simply count all user accounts when measuring its Family community?|That count would misrepresent the community size.|6 would not reflect the actual size of our community
meta-2024|outlook|How does Meta expect to split 2025 Reality Labs operating spending between wearables and the metaverse?|Approximately half on each.|9 50% of our Reality Labs operating expenses on our wearables initiatives, and the remaining 50% on our metaverse initiatives
meta-2024|revenue|What two levers explain Meta's 2024 advertising revenue growth?|More delivered impressions and higher average price per ad.|74 increases in ad impressions delivered and average price per ad
meta-2024|expense|What made Reality Labs costs and expenses increase during 2024?|Higher employee compensation and infrastructure spending.|76 increases in employee compensation and infrastructure costs
meta-2024|management|Why did Meta use more cash for investing in 2024 than in 2023?|Increased net purchases of marketable debt securities and property and equipment.|78 increases in net purchases of marketable debt securities and property and equipment
meta-2024|multi-section|What drove the growth in ad impressions delivered during 2024 and what offset the benefit of higher advertising revenue for FoA operating income?|User and engagement growth, offset by higher costs and expenses.|74 increases in users and their engagement on our products|76 partially offset by an increase in costs and expenses
amazon-2025|outlook|At scale, what annual capital spending savings does Amazon expect from Trainium?|Tens of billions per year.|5 tens of billions of capex dollars per year
amazon-2025|outlook|When does Amazon expect to monetize much of the AWS capital investment planned for 2026?|During 2027 and 2028.|6 much of which will be monetized in 2027-2028
amazon-2025|strategy|In the reproduced long-term shareholder letter, what fundamental measure of success did Amazon identify?|Long-term shareholder value creation.|9 shareholder value we create over the long term
costco-2023|strategy|What benefits beyond quality does Costco attribute to the Kirkland Signature brand for its own business?|Cost reduction, differentiation and generally better margins.|14 help lower costs, differentiate our merchandise offerings, and generally earn higher margins
costco-2023|revenue|Which three developments boosted Costco membership fee revenue in 2023?|New sign-ups, upgrades to Executive and another week.|31 new member sign-ups, upgrades to Executive membership, and the benefit of an additional week
costco-2023|management|What explains the 2023 rise in Costco interest income?|Higher global interest rates and larger average cash and investment balances.|32 higher global interest rates and higher average cash and investment balances
costco-2023|expense|What does Costco say its interest expense mainly relates to?|Senior Notes and financing leases.|32 Senior Notes and financing leases
costco-2023|multi-section|Which activities supply most operating cash at Costco and what are the main financing cash outflows?|Sales and membership fees supply cash. Dividends, repurchases and withholding taxes consume it.|33 primarily from net sales and membership fees|34 payment of dividends, repurchases of common stock, and withholding taxes on stock-based awards
walmart-2022|strategy|What role does Walmart want trust to play in its corporate strategy?|A competitive advantage.|8 make trust a competitive advantage
walmart-2022|risk|Which four types of laws does Walmart specifically expect suppliers to comply with?|Labor, safety, anti-corruption and environmental laws.|20 labor, safety, anti-corruption and environmental laws
walmart-2022|management|What led Walmart to record a loss on extinguishment of debt in fiscal 2022?|Early retirement of higher-rate long-term debt to lower future interest expense.|41 early retirement of certain higher rate long-term debt to reduce interest expense
walmart-2022|revenue|Which divestitures drove the drop in Walmart International net sales in fiscal 2022?|Asda and Seiyu.|42 divestitures of Asda and Seiyu
berkshire-2023|risk|What management safeguards does Berkshire cite to mitigate succession risk?|The board succession plan and managers of diversified operating units.|49 succession plan, together with the outstanding managers running our numerous and highly diversified operating units
berkshire-2023|expense|Why did GEICO underwriting expenses decline in 2022 versus 2021?|Lower advertising and employee-related costs.|62 significant reductions in advertising costs and lower employee-related costs
berkshire-2023|management|Why were life and health benefits incurred lower in 2022 than 2021?|Elevated pandemic-related life claims in the prior year.|65 high pandemic-related life claims""".splitlines():
    doc,cat,q,answer,*anchors=line.split('|')
    refs=[]
    for a in anchors:
        page,phrase=a.split(' ',1)
        assert phrase in " ".join(pdf(doc,int(page))),a
        refs.append(dict(company=issuer(doc),year=int(doc[-4:]),document=doc+".pdf",page=int(page),evidence=phrase))
    add("narrative",cat,q,[doc],answer,refs)
for line in """unanswerable|amazon-2025|Which customer will sign Amazon's largest AWS contract in 2040?
unanswerable|apple-2022|Which individual will buy the billionth iPad Pro?
unanswerable|costco-2023|What will be the exact address of the warehouse Costco opens first in 2039?
ambiguous|meta-2024|Can you compare the two biggest numbers here?
ambiguous|walmart-2022|What was the rate for Walmart?
ambiguous|apple-2024|Show me Apple's ratio for the quarter we discussed.
unavailable year|amazon-2025|Report actual capital expenditures for the year ended December 2036 for Amazon.
unavailable year|costco-2022|What was Costco's closing shareholders' equity in FY1987?
unavailable year|meta-2022|Provide the 1999 diluted EPS for Meta Platforms.
unsupported company|walmart-2022|What did Home Depot pay for capital expenditures during 2022?
unsupported company|apple-2024|Give Sony's fiscal 2024 current liabilities.
unsupported company|berkshire-2023|State JPMorgan's operating cash flow for FY2023.
missing metric|apple-2022|What was Apple's 2022 net income attributable specifically to purple iPhone sales?
missing metric|costco-2023|How much operating income did Costco earn from hot dog combos alone in 2023?
missing metric|meta-2024|What was Meta's 2024 cost of revenue specifically for Instagram dark mode?""".splitlines():
    cat,doc,q=line.split('|')
    add('reliability',cat,q,[doc],'Ask for clarification' if cat=='ambiguous' else 'Abstain',[],
        scope=dict(document=doc+'.pdf',page=None,reason=cat,requested_year=next(iter(re.findall(r'(?:19|20)\d\d',q)),None),
            requested_company=next((x for x in ('Home Depot','Sony','JPMorgan') if x in q),issuer(doc))))
assert len(cases)==80
def norm(q):return re.sub(r'\W+','',q.lower())
prior=[]
for file in [OUT.parent/'questions.json',OUT.parents[1]/'questions.json',OUT.parents[1]/'narrative-questions.json',OUT.parents[1]/'v2.json']:
    prior.extend(json.loads(file.read_bytes()))
qs={norm(c['question']) for c in cases}
assert len(qs)==80 and not qs.intersection(norm(c['question']) for c in prior)
docs={d for c in cases for d in c['reports']}
assert docs.isdisjoint({d for c in prior[:80] for d in c['reports']})
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def freeze(name,obj):
    data=json.dumps(obj,indent=2).encode()
    f=OUT/name
    if f.exists():assert f.read_bytes()==data
    else:f.write_bytes(data)
freeze('questions.json',cases)
freeze('hashes.json',{**{d:digest(path(d)) for d in sorted(docs)},'questions':digest(OUT/'questions.json')})
print(len(cases),len(docs),len(prior),digest(OUT/'questions.json'))