PL = dict(
    akzo=[160, 172, 172, 188, 184],
    asian=[297, 377, 415, 443, 463],
    berger=[262, 316, 414, 406, 402],
    indigo=[108, 134, 204, 202, 214],
    nerolac=[310, 320, 320, 338, 338],
    shalimar=[141, 178, 192, 187, 189],
    sirca=[149, 177, 176, 178, 260],
)
SOLO = dict(
    akzo=[96, 110, 104, 114, 114],
    asian=[220, 288, 322, 352, 366],
    berger=[178, 224, 322, 304, 298],
    indigo=[108, 134, 144, 140, 150],
    nerolac=[252, 262, 260, 276, 272],
    shalimar=[93, 112, 127, 119, 122],
    sirca=[123, 146, 145, 149, 214],
)
import re


def anchors(key):
    c, y = key.split("-")
    n = int(y) - 2022
    return SOLO[c][n], PL[c][n]


def section(key, i, text):
    solo, group = anchors(key)
    h = text[:420].lower()
    basis = "standalone" if i < group - 2 or solo == group else "consolidated"
    if i in (solo, group):
        return "Profit and loss", basis
    if any(0 < a - i <= (2 if key.startswith("asian") else 1) for a in (solo, group)):
        return "Balance sheet", basis
    if i >= solo - 2:
        if "cash flow" in h and "activities" in text.lower():
            return "Cash flows", basis
        return "Notes and financial disclosures", basis
    for name, rx in [
        (
            "Management discussion",
            "management discussion|management.s discussion|discussion and analysis|md&a",
        ),
        ("Risk", "risk management|principal risks|risk mitigation"),
        ("Governance", "governance|board of directors|directors. report"),
        ("Audit", "auditor.s report|independent auditor"),
        ("Sustainability", "sustainability|brsr"),
    ]:
        if re.search(rx, h):
            return name, "report"
    return "Annual review", "report"
