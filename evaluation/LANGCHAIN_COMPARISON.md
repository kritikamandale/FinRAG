# LangChain matched comparison

The same 50 selected-report questions, reference answers and statement inputs are used in both runs. The live comparison also requires identical configured Gemini model names. The [metric definitions](RAG_EVALUATION_REPORT.md) apply to both columns. The runner scores structured retrieval, selection, calculation and citation rendering before any presentation-only comparison lines. The full request pipeline is checked separately in tests/test_langchain.py.

## Local

Metric | N | Before | LangChain
---|---:|---:|---:
recall | 45 | 100.0% | 100.0%
precision | 45 | 31.1% | 31.1%
mrr | 45 | 1.000 | 1.000
docs | 45 | 100.0% | 100.0%
numeric | 45 | 100.0% | 100.0%
correct | 50 | 100.0% | 100.0%
calculation | 10 | 100.0% | 100.0%
citation | 45 | 100.0% | 100.0%
completeness | 45 | 100.0% | 100.0%
unsupported | 45 | 0.0% | 0.0%
unavailable | 5 | 100.0% | 100.0%
scope | 50 | 100.0% | 100.0%
cross | 20 | 100.0% | 100.0%
units | 45 | 100.0% | 100.0%

Cases that went from correct to incorrect · none

Changed top-five candidates · none

Changed scored answer text · none

## Gemini

Metric | N | Before | LangChain
---|---:|---:|---:
recall | 45 | 100.0% | 100.0%
precision | 45 | 31.1% | 31.1%
mrr | 45 | 1.000 | 1.000
docs | 45 | 100.0% | 100.0%
model | 50 | 100.0% | 100.0%
numeric | 45 | 100.0% | 100.0%
correct | 50 | 100.0% | 100.0%
calculation | 10 | 100.0% | 100.0%
citation | 45 | 100.0% | 100.0%
completeness | 45 | 100.0% | 100.0%
unsupported | 45 | 0.0% | 0.0%
unavailable | 5 | 100.0% | 100.0%
scope | 50 | 100.0% | 100.0%
cross | 20 | 100.0% | 100.0%
units | 45 | 100.0% | 100.0%

Cases that went from correct to incorrect · none

Changed top-five candidates · none

Changed scored answer text · none
