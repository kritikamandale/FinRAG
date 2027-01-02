"""Second reading of a question that got no figure: fix spelling and a few everyday wordings.

It runs only after the first reading failed, so a question that is understood never changes. The
new wording is reported back with the answer. Words found in the embedding model's dictionary are real
words and stay, so "merger" never becomes "Berger". A correction needs one clear candidate.
"""

import json
import re
from functools import lru_cache

from .encoder import MODEL
from .glossary import TERMS
from .operations import FILLERS

COMPANY_WORDS = "asian paints paint berger akzo nobel dulux nerolac kansai indigo shalimar sirca".split()
MEASURE_WORDS = """
    revenue revenues sales profit profits margin margins income ebitda ebit growth assets liabilities equity ratio cash flow
    flows inventory inventories receivables payables turnover expenses expense costs depreciation capital employed expenditure
    return current quick working operating gross total finance employee advertising promotion exceptional items loss debt
    borrowings free capex materials material
""".split()
OPERATION_WORDS = """
    percentage percent absolute amount value figure figures change changes changed increase increased decrease decreased decline
    declined grow grew standalone consolidated basis points crore crores lakh lakhs million billion thousand rupees between from
    highest lowest compare comparison which what when companies company years year before after trade equivalents india show
""".split()
TOPIC_WORDS = """
    price prices demand risk risks dealer dealers distribution outlook strategy inflation competition management
    manufacturing capacity products product customers market rural urban industrial decorative business segment did does say said
    about explain describe discuss
""".split()
KNOWN = {
    w
    for w in [*COMPANY_WORDS, *MEASURE_WORDS, *OPERATION_WORDS, *TOPIC_WORDS, *FILLERS]
    + [w for name in TERMS for w in re.findall("[a-z]+", name.lower())]
    if len(w) > 3
}
# Frequent mistakes that are too short or too ambiguous for the general rule.
FREQUENT = dict(
    wich="which", whic="which", wha="what", rato="ratio", rati="ratio", waht="what", wat="what", wht="what", whta="what", teh="the", hte="the", fo="of", adn="and",
    pls="please", plz="please", companys="companies", comparision="comparison", aftr="after", befor="before", yr="year", yrs="years",
    cr="crore", crs="crore", assests="assets", assest="assets", ebidta="ebitda", ebidtda="ebitda", ebitdaa="ebitda",
)  # fmt: skip
REAL = {"ebita", "emulsions", "primers"}  # Real words that the dictionary lacks.
_OTHER_TURNOVER = r"(?<!inventory )(?<!inventories )(?<!stock )(?<!receivable )(?<!receivables )(?<!payable )(?<!payables )"
_OTHER_TURNOVER += r"(?<!debtor )(?<!debtors )(?<!creditor )(?<!creditors )(?<!asset )(?<!assets )(?<!employee )(?<!staff )"
_MEASURE = r"(?=(?:total |net |operating |consolidated |standalone )*(?:revenue|sales|turnover|profit|income|ebit|pat\b|pbt\b|cash|assets))"
WORDINGS = [
    (r"\bwhat['’]?s\b", "what is"),
    (r"\bakzo noble\b", "akzo nobel"),
    (r"\b(asian|berger|nerolac|indigo|shalimar|sirca) (?:pants?|pains?|prints?|pints?)\b", r"\1 paints"),
    (r"\b(?:who|which (?:company|one|firm|brand)|what company) (?:earned|earns|made|makes|has|had|got|generated|generates) (?:the )?(?:most|maximum|max|biggest|top) " + _MEASURE, "which company had the highest "),
    (r"\b(?:who|which (?:company|one|firm|brand)|what company) (?:earned|earns|made|makes|has|had|got|generated|generates) (?:the )?(?:least|minimum|min) " + _MEASURE, "which company had the lowest "),
    (r"\b(?:the )?top (?:company|firm|brand) (?:by|in|for|with) " + _MEASURE, "which company had the highest "),
    (r"\b(?:most|maximum|max|biggest) " + _MEASURE, "highest "),
    (r"\b(?:least|minimum|min) " + _MEASURE, "lowest "),
    (_OTHER_TURNOVER + r"\bturnover\b(?! ratio)", "revenue"),  # In India, a company's turnover is its revenue.
]  # fmt: skip


@lru_cache(maxsize=1)
def dictionary():
    """About 20,000 English words that the embedding model knows as whole words."""
    try:
        vocabulary = json.loads((MODEL / "tokenizer.json").read_text(encoding="utf8"))["model"]["vocab"]
    except (OSError, ValueError, KeyError):
        return None
    return frozenset(w for w in vocabulary if len(w) > 3 and w.isascii() and w.isalpha())


def distance(a, b, limit=2):
    """Insertions, deletions, substitutions and swaps of neighbours between two words, up to limit + 1."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    before, last = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            cost = min(last[j] + 1, row[-1] + 1, last[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                cost = min(cost, before[j - 2] + 1)
            row.append(cost)
        before, last = last, row
    return min(last[-1], limit + 1)


def one_meaning(candidates, word):
    """The best candidate when all of them mean the same to the engine, otherwise the word itself."""
    singular = {c.removesuffix("s") for c in candidates}
    if len(singular) > 1 and not set(candidates) <= FILLERS:
        return word
    return min(candidates, key=lambda c: (abs(len(c) - len(word)), c))


@lru_cache(maxsize=1024)
def correct_word(word):
    """The one known word this was meant to be, or the word itself."""
    if word in FREQUENT:
        return FREQUENT[word]
    real = dictionary()
    if real is None or len(word) < 4 or len(word) > 18 or word in KNOWN or word in REAL or word in real:
        return word
    limit = 2 if len(word) >= 8 else 1
    near = {}
    for known in KNOWN:
        # People rarely type a wrong first letter. They may swap it, leave it out or hit another key before it.
        slipped = len(word) > 4 and (known[1:] == word or word[1:] == known)
        if known[0] == word[0] or known[:2] == word[1::-1] or slipped:
            near.setdefault(distance(word, known, limit), []).append(known)
    for step in range(1, limit + 1):
        if step in near:
            return one_meaning(near[step], word)
    return word


def reread(question, wordings=True):
    """The question with its spelling corrected, and its wording too if asked. None when nothing changes."""

    def fix(match):
        word = match[0]
        fixed = correct_word(word.lower())
        if fixed == word.lower():
            return word
        return fixed.capitalize() if word[0].isupper() else fixed

    text = question
    for pattern, words in WORDINGS[:1]:  # "whats" stands for two words.
        text = re.sub(pattern, words, text, flags=re.I)
    text = re.sub(r"[A-Za-z]+", fix, text)
    for pattern, words in WORDINGS[1:] if wordings else ():
        text = re.sub(pattern, words, text, flags=re.I)
    return text if text != question else None
