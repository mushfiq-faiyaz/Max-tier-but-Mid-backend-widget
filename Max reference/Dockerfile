FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Ensure model cache path is persistent inside the image
ENV FASTEMBED_CACHE_PATH=/app/.fastembed_cache

# Strict thread limits to prevent multi-threaded memory spikes on shared cloud CPUs
ENV OMP_NUM_THREADS=1
ENV OPENBLAS_NUM_THREADS=1
ENV MKL_NUM_THREADS=1
ENV VECLIB_MAXIMUM_THREADS=1
ENV NUMEXPR_NUM_THREADS=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for Docker caching)
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=100 --retries=5 -r requirements.txt

# Pre-download the models so they are baked into the Docker image
RUN python -c "from fastembed import TextEmbedding; from fastembed.rerank.cross_encoder import TextCrossEncoder; list(TextEmbedding('sentence-transformers/all-MiniLM-L6-v2', threads=1, extra_session_options={'enable_cpu_mem_arena': False}).embed(['warmup'])); list(TextCrossEncoder('Xenova/ms-marco-MiniLM-L-6-v2', threads=1, extra_session_options={'enable_cpu_mem_arena': False}).rerank('warmup', ['doc']))"

# Copy the rest of the app
COPY . .

# Pre-build the knowledge base during build time so runtime startup never parses PDFs
RUN python ingest.py

# Expose the port
EXPOSE 8000

# Run the app
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
