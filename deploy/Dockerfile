# One small container for Hugging Face Spaces and Railway: the API also serves the built page.
FROM python:3.12-slim AS packages
RUN apt-get update && apt-get install -y --no-install-recommends binutils
COPY requirements.txt .
RUN pip install --no-cache-dir --no-compile --no-deps --require-hashes --only-binary=:all: \
      --target /packages -r requirements.txt \
 && cd /packages \
 && rm -rf bin onnxruntime/transformers onnxruntime/tools onnxruntime/quantization \
 && find . -type d -name tests -prune -exec rm -rf {} + \
 && find . -name '*.pyi' -delete \
 && find . -name '*.so*' -type f -exec strip --strip-debug {} +

FROM python:3.12-slim
# Hugging Face runs containers as user 1000. It only writes report PDFs to /tmp.
RUN useradd --uid 1000 --no-create-home --shell /usr/sbin/nologin finrag
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860 \
    FINRAG_SECURE_COOKIE=1 HF_HUB_OFFLINE=1 LANGSMITH_TRACING=false \
    OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \
    MALLOC_MMAP_THRESHOLD_=131072 MALLOC_TRIM_THRESHOLD_=131072
WORKDIR /app
COPY --from=packages /packages /usr/local/lib/python3.12/site-packages
COPY models models
COPY data data
COPY evaluation evaluation
COPY ui ui
COPY scripts scripts
COPY finrag finrag
USER 1000
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=4s --start-period=30s CMD ["python","-c","import os,urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health',timeout=3).read()"]
# One worker: sessions and rate limits live in its memory.
CMD ["sh","-c","exec python -m uvicorn finrag.api:app --host 0.0.0.0 --port ${PORT} --workers 1 --no-access-log --no-proxy-headers --no-server-header"]
