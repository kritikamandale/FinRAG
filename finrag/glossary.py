"""Search vocabulary. Related terms expand retrieval only, never numeric equivalence."""

from .ratios import FORMULAS

TERMS = {}


def add(term, definition, related, section, synonyms="", abbr="", company=None):
    TERMS[term] = dict(
        definition=definition,
        metrics=related.split("|"),
        sections=section.split("|"),
        synonyms=synonyms.split("|") if synonyms else [],
        abbreviations=[abbr] if abbr else [],
        company_terms=company or {},
    )


for name, meaning, syn in [
    (
        "decorative paints",
        "Finishes for buildings and interiors",
        "architectural paints|decorative business",
    ),
    (
        "industrial coatings",
        "Coatings applied to manufactured goods or equipment",
        "industrial paints",
    ),
    (
        "automotive coatings",
        "Vehicle finishes for factories and repair shops",
        "automotive paints|auto refinish",
    ),
    (
        "protective coatings",
        "Finishes designed to resist corrosion or chemical attack",
        "anti-corrosive",
    ),
    ("wood coatings", "Finishes for wood and furniture", "wood finishes"),
    ("powder coatings", "Dry coatings fused onto a surface", "powder paints"),
    (
        "water-based paints",
        "Paints carried primarily in water",
        "water borne|waterborne",
    ),
    (
        "solvent-based paints",
        "Paints carried in organic solvent",
        "solvent borne|solventborne",
    ),
    ("dealer network", "Dealers selling the issuer’s products", "dealerships|dealers"),
    (
        "distribution network",
        "Channels and facilities delivering goods to customers",
        "distribution channels",
    ),
    (
        "manufacturing capacity",
        "Production volume possible per stated period",
        "installed capacity",
    ),
]:
    add(
        name,
        meaning,
        "revenue|capex",
        "Management discussion|Annual review|Segment reporting",
        syn,
    )
for name, meaning, syn in [
    ("pigments", "Particles providing colour or opacity", "colourants"),
    ("titanium dioxide", "White pigment used for opacity", "titania"),
    ("resins", "Film-forming binders", "binders"),
    ("solvents", "Liquids that dissolve or disperse ingredients", "thinners"),
    (
        "additives",
        "Ingredients modifying properties such as drying or flow",
        "modifiers",
    ),
    ("packaging", "Containers and materials used for shipment", "packing materials"),
    (
        "raw materials",
        "Materials consumed in production, distinct from purchases",
        "input costs|material costs|cost of materials consumed",
    ),
]:
    add(
        name,
        meaning,
        "raw materials|inventory",
        "Risk|Management discussion|Notes",
        syn,
        "TiO2" if name == "titanium dioxide" else "",
        {
            "Indigo": "Cost of raw materials and components consumed",
            "Sirca": "Cost of Material Consumed",
        }
        if name == "raw materials"
        else {},
    )
for term, meaning, syn, abbr in [
    (
        "revenue",
        "Income from operations excluding other income",
        "revenue from operations|sales",
        "",
    ),
    ("gross profit", "Revenue less cost of goods sold", "gross earnings", "GP"),
    (
        "PAT",
        "Period profit or loss after tax before attribution",
        "net profit|profit for the year",
        "PAT",
    ),
    (
        "operating expenses",
        "Costs of operations under the stated convention",
        "operating costs",
        "OPEX",
    ),
    (
        "inventory",
        "Stock held for sale or production",
        "inventories|inventory management",
        "",
    ),
    ("receivables", "Current amounts due from customers", "trade receivables", "AR"),
    ("payables", "Trade obligations to suppliers", "trade payables", "AP"),
    (
        "operating cash flow",
        "Net cash from operating activities",
        "cash flow from operations",
        "CFO",
    ),
    (
        "capex",
        "Cash purchases of long-lived assets under the cited line",
        "capital expenditure",
        "CAPEX",
    ),
]:
    add(
        term,
        meaning,
        term,
        "Financial statements|Notes",
        syn,
        abbr,
        {"Asian Paints": "Revenue from operations note total"}
        if term == "revenue"
        else {},
    )
for term, formula in FORMULAS.items():
    if term not in TERMS:
        add(
            term,
            formula,
            term,
            "Financial statements|Notes",
            {"ROCE": "return on capital employed", "ROE": "return on equity"}.get(
                term, ""
            ),
            term if term.isupper() else "",
        )
