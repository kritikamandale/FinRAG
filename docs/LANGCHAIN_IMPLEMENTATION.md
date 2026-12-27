# LangChain implementation

The environment uses langchain-core 1.9.6, langchain-text-splitters 1.2.0 and langchain-google-genai 4.6.1. AnnualReport implements BaseLoader and yields Document objects with report, page and side metadata. RecursiveCharacterTextSplitter applies section-specific lengths. Statement pages remain intact.

The Evidence BaseRetriever returns typed documents. In finrag/research.py, RunnableLambda stages understand the question, identify issuers, identify metrics, resolve periods, classify, choose depth, retrieve, validate context, compute, generate, verify and format. Tracing is disabled for the request. The shared provider uses ChatPromptTemplate, JSON schema, a bound Gemini chat model and StrOutputParser. Only selected substrings from supplied documents survive validation.

BGE-small-en-v1.5 uses the pinned Xenova quantized ONNX weights, CLS pooling, batch size 16, 384 dimensions and L2 normalisation. IndexFlatIP scores normalised inner products. A compact section and vocabulary representation of up to 340 characters feeds dense indexing. Full text is retained for lexical search and inspection. The evaluation includes a BGE-only page retrieval baseline for the topic searches. No fine-tuning occurred.
