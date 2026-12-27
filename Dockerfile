FROM python:3.12-slim AS api
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 FINRAG_CONTAINER=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && useradd -u 10001 -M finrag
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY finrag finrag
COPY scripts scripts
COPY evaluation/results.json evaluation/results.json
USER finrag
CMD ["sh","-c","exec python -m uvicorn finrag.api:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"]

FROM node:22-bookworm-slim AS ui
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 FINRAG_CONTAINER=1
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0","-p","3000"]
