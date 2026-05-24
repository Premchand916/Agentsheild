# ==========================================
# Builder Stage
# ==========================================
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir build && \
    python -m build --wheel

# ==========================================
# Final Production Stage
# ==========================================
FROM python:3.12-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create a non-privileged user and group
RUN groupadd -g 10001 agentshield && \
    useradd -u 10001 -g agentshield -m -s /bin/bash agentshield

# Copy built wheel from builder stage
COPY --from=builder /app/dist/*.whl ./
COPY .env.example .env

# Install the wheel package along with its production dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir *.whl

# Create directories for policies and logs and change ownership
RUN mkdir -p /app/policies /app/logs && \
    chown -R agentshield:agentshield /app

# Switch to non-root user
USER agentshield

EXPOSE 8340

ENV AGENTSHIELD_HOST=0.0.0.0
ENV AGENTSHIELD_PORT=8340
ENV LOG_LEVEL=info

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8340/health || exit 1

CMD ["uvicorn", "agentshield.main:app", "--host", "0.0.0.0", "--port", "8340"]
