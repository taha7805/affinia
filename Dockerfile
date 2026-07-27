# Single container: FastAPI (internal :8000) + Next.js (public :7860).
# Suitable for self-hosting and Hugging Face Spaces (sdk: docker, app_port: 7860).
FROM python:3.10-slim

# Node.js 20 to build the Next.js frontend
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates bash \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python (serving) deps
COPY requirements-serve.txt .
RUN pip install --no-cache-dir -r requirements-serve.txt

# Frontend deps (cached layer) then the rest of the repo
COPY web/package.json web/package-lock.json* web/
RUN cd web && npm install
COPY . .
RUN cd web && npm run build

# HF Spaces sets a writable HOME; keep model/transformers caches there
ENV HF_HOME=/tmp/hf \
    API_ORIGIN=http://127.0.0.1:8000 \
    PORT=7860 \
    TF_CPP_MIN_LOG_LEVEL=3

EXPOSE 7860
CMD ["bash", "docker/start.sh"]
