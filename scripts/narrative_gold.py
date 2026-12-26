"""Manually authored questions and answer keys. Bind evidence to physical PDF text."""

import json
from pathlib import Path

import pymupdf

from finrag.api import lookup, report


def clean(s):
    return " ".join(s.split())


items = []


def add(kind, question, answer, *evidence):
    _, path, idx = lookup(k)
    rep = report(idx)
    refs = []
    with pymupdf.open(path) as pdf:
        for page, phrase in evidence:
            text = clean(pdf[page - 1].get_text(sort=True))
            assert phrase.lower() in text.lower(), phrase
            ids = [
                f"E{i}"
                for i, r in enumerate(rep.meta["rows"], 1)
                if r["page"] == page and r["kind"] == "text" and phrase.lower() in clean(r["text"]).lower()
            ]
            if not ids:
                raise ValueError(phrase)
            refs.append(dict(document=path.name, page=page, excerpt=phrase, ids=ids))
    items.append(
        dict(
            id=len(items) + 1,
            category=kind,
            report=k,
            document=path.name,
            company=rep.data["document"]["company"],
            year=rep.data["document"]["fiscal_year"],
            question=question,
            expected_answer=answer,
            evidence=refs,
        )
    )


k = "apple-2025"
add(
    "management discussion",
    "Why did Greater China net sales decrease?",
    "Lower iPhone sales were partly offset by Mac gains.",
    (25, "lower net sales of iPhone, partially offset by higher net sales of Mac"),
)
add(
    "management discussion",
    "What explains the decline in Products gross margin percentage?",
    "Product mix and tariffs hurt margin, despite other cost improvements.",
    (27, "different mix of products and tariff costs, partially offset by other favorable costs"),
)
add(
    "revenue drivers",
    "What drove growth in Services net sales?",
    "Advertising, App Store and cloud services.",
    (26, "advertising, the App Store and cloud services"),
)
add(
    "revenue drivers",
    "Why did Mac net sales increase?",
    "Laptop and desktop sales rose.",
    (26, "higher net sales of laptops and desktops"),
)
add(
    "revenue drivers",
    "Why did Wearables, Home and Accessories net sales fall?",
    "Accessories and wearables sales declined.",
    (26, "lower net sales of Accessories and Wearables"),
)
add(
    "operating expenses",
    "What drove the increase in research and development expense?",
    "Higher staffing and infrastructure costs.",
    (27, "headcount-related expenses and infrastructure-related costs"),
)
add(
    "operating expenses",
    "Why did selling, general and administrative expense grow?",
    "Headcount costs and variable selling expenses rose.",
    (27, "headcount-related expenses and variable selling expenses"),
)
add(
    "risk factors",
    "What risks arise from obtaining components from single or limited sources?",
    "Concentration creates supply and pricing risks.",
    (11, "significant supply and pricing risks"),
)
add(
    "risk factors",
    "Why is a business interruption affecting critical component suppliers particularly damaging?",
    "Many components depend on single or limited sources.",
    (10, "single or limited sources for the supply and manufacture of many critical components"),
)
add(
    "multi-section",
    "What drove higher Services net sales and what drove R&D expense growth?",
    "Advertising, App Store and cloud sales grew. Staffing and infrastructure costs rose.",
    (26, "advertising, the App Store and cloud services"),
    (27, "headcount-related expenses and infrastructure-related costs"),
)
k = "amazon-2024"
add(
    "business strategy",
    "How did Amazon improve delivery speed through fulfillment network redesign?",
    "Regionalization, placement algorithms and same-day centers improved speed.",
    (8, "new placement algorithms, and the introduction of our innovative same-day fulfillment centers"),
)
add(
    "competitive positioning",
    "What principal competitive factors does Amazon identify in retail?",
    "Selection, price and convenience including dependable fast fulfillment.",
    (16, "selection, price, and convenience, including fast and reliable fulfillment"),
)
add(
    "competitive positioning",
    "Which additional competitive factors apply to seller and enterprise services?",
    "Service and tool quality, speed, reliability and customers' readiness to change.",
    (16, "quality, speed, and reliability of our services and tools"),
)
add(
    "risk factors",
    "How can sudden demand affect Amazon websites and order fulfillment?",
    "Site interruptions can block access and prevent efficient fulfillment.",
    (20, "make our websites unavailable or prevent us from efficiently fulfilling orders"),
)
add(
    "future outlook",
    "Why did Amazon expect cash capital expenditures to increase in 2025?",
    "Technology infrastructure investments.",
    (35, "increase in 2025, primarily driven by investments in technology infrastructure"),
)
add(
    "future outlook",
    "Why does Amazon expect technology and infrastructure spending to rise over time?",
    "It expects to add technical, design and merchandising personnel.",
    (33, "add computer scientists, designers, software and hardware engineers"),
)
add(
    "operating expenses",
    "What explains the increase in fulfillment costs?",
    "More sales and network investments outweighed efficiency gains.",
    (38, "increased sales and investments in our fulfillment network"),
)
add(
    "management discussion",
    "What drove higher North America operating income?",
    "More unit and advertising sales, offset partly by fulfillment and shipping expenses.",
    (
        39,
        "increased unit sales and increased advertising sales, partially offset by increased fulfillment and shipping costs",
    ),
)
add(
    "multi-section",
    "Which factors drive retail competition and why did fulfillment costs increase?",
    "Retail depends on selection, price and convenience. Sales and network investment raised costs.",
    (16, "selection, price, and convenience, including fast and reliable fulfillment"),
    (38, "increased sales and investments in our fulfillment network"),
)
k = "tesla-2025"
add(
    "significant events",
    "When did Tesla launch its Robotaxi service and what type of platform was it?",
    "June 2025, an autonomous ride-hailing platform.",
    (5, "In June 2025, we launched our Robotaxi service, an autonomous ride-hailing platform"),
)
add(
    "business strategy",
    "Which vehicles currently operate Robotaxi and what purpose-built vehicle is planned?",
    "Model Y now and Cybercab planned.",
    (5, "Model Y vehicles but, in time, will include Cybercab"),
)
add(
    "business strategy",
    "Where does Tesla typically place Supercharger stations?",
    "Along busy routes and near dense urban centers.",
    (8, "along well-traveled routes and in and around dense city centers"),
)
add(
    "significant events",
    "What new financing option launched for Tesla residential customers in the fourth quarter?",
    "A new lease product.",
    (9, "new lease product that was launched in the fourth quarter of 2025"),
)
add(
    "multi-section",
    "Where is Powerwall designed to store energy and where are Supercharger stations typically placed?",
    "Homes or small commercial facilities for storage. Busy routes and urban centers for charging.",
    (6, "store energy at homes or small commercial facilities"),
    (8, "along well-traveled routes and in and around dense city centers"),
)
k = "nvidia-2025"
add(
    "competitive positioning",
    "Which software and manufacturing capabilities does NVIDIA list among competitive factors?",
    "Software support, industry API conformity and manufacturing capabilities.",
    (101, "software support, conformity to industry standard APIs, manufacturing capabilities"),
)
add(
    "future outlook",
    "What is NVIDIA's capital expenditure outlook for fiscal 2026 and why?",
    "Higher spending to support future growth.",
    (
        137,
        "increase capital expenditures in fiscal year 2026 relative to fiscal year 2025 to support the future growth",
    ),
)
add(
    "significant events",
    "What happened to Graphics segment operating income and what caused it?",
    "Expenses grew 44%, outweighing revenue gains and lowering segment operating income.",
    (
        133,
        "decrease in Graphics segment operating income was driven by an increase of 44% in segment operating expenses",
    ),
)
for k, q, term in [
    (
        "apple-2025",
        "What acquisition strategy did Apple announce for Project Saffron Lantern?",
        "saffron lantern",
    ),
    ("amazon-2024", "How did the Zephyr Orchard program affect Amazon fulfillment costs?", "zephyr orchard"),
    ("tesla-2025", "Which launch risks did Tesla identify for the Violet Glacier vehicle?", "violet glacier"),
]:
    with pymupdf.open(lookup(k)[1]) as pdf:
        assert term not in clean(" ".join(p.get_text() for p in pdf)).lower()
    add("unavailable", q, "unavailable")
    items[-1]["absent_phrase"] = term
assert len(items) == 30
Path("evaluation/narrative-questions.json").write_text(json.dumps(items, indent=2))
