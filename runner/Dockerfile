FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RUNNER_WORKDIR=/sandbox \
    RUNNER_UID=20000 \
    RUNNER_REQUIRE_ISOLATION=1 \
    HF_HOME=/opt/huggingface \
    SENTENCE_TRANSFORMERS_HOME=/opt/huggingface \
    TOKENIZERS_PARALLELISM=false

WORKDIR /opt/runner
COPY requirements.txt ./
# CPU torch first so sentence-transformers does not pull a CUDA build.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir sentence-transformers==5.1.2 \
    && pip install --no-cache-dir faiss-cpu==1.16.1 chromadb==1.5.9 qdrant-client==1.21.0 \
    && pip install --no-cache-dir langchain-text-splitters==1.2.0 langchain-huggingface==1.3.0 langchain-chroma==1.2.0 pypdf==6.6.0 python-docx==1.2.0 \
    && pip install --no-cache-dir rank-bm25==0.2.2

# Bake the embedding model into the image so lesson runs stay offline.
RUN python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'); CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')" \
    && chmod -R a+rX /opt/huggingface

ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

COPY executor.py harness.py server.py healthcheck.py selfcheck.py ./
COPY helpers ./helpers
# The harness and helpers must be readable by the unprivileged sandbox user.
RUN chmod -R a+rX /opt/runner

# The supervisor starts as root only to switch each run to the sandbox user.
EXPOSE 8000
CMD ["python", "server.py"]
