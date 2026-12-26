"""Produce a fictional two-page fixture with real PDF drawing primitives."""
from pathlib import Path

import pymupdf as pdf


def create(target):
    doc = pdf.open()
    for title in ("Operating review", "Income statement"):
        page = doc.new_page()
        page.insert_text((48, 65), "NORTHSTAR TOOLS    /    FY 2025    /    FICTIONAL EXAMPLE",
                         fontsize=11, color=(0, .4, .4))
        page.insert_text((48, 115), title, fontsize=23)
    doc[0].insert_text((48, 160), "Sales grew because the company shipped more units to existing distributors.")
    doc[0].insert_text((48, 195), "Higher freight charges partly offset the benefit of those shipments.")
    page = doc[1]
    page.insert_text((48, 153), "Consolidated figures (USD millions)")
    rows = [["Metric", "FY 2023", "FY 2024", "FY 2025"],
            ["Revenue", "100", "120", "150"],
            ["Operating expenses", "70", "80", "90"],
            ["Net profit", "30", "40", "60"]]
    xs = [48, 235, 335, 435, 535]
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            top = 175 + i * 39
            page.draw_rect((xs[j], top, xs[j+1], top+39), color=(.2, .4, .5),
                           fill=(.85, .94, .95) if not i else None)
            page.insert_text((xs[j]+10, top+24), cell)
    doc.save(target)
    doc.close()


if __name__ == "__main__":
    create(Path(__file__).resolve().parents[1] / "examples/northstar.pdf")
