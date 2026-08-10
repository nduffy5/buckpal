# ============================================================
# Stage 1 – builder
# Install all Python dependencies into an isolated virtual env
# ============================================================
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build tools (needed by some C-extension wheels)
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*

# Create a virtual environment that we will copy to the runtime stage
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies first (layer-cache friendly)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt


# ============================================================
# Stage 2 – runtime
# Minimal image: only the venv + application source
# ============================================================
FROM python:3.12-slim AS runtime

# Document the environment variable that callers must/may inject
ENV TRANSFER_THRESHOLD=1000000

# Activate the virtual environment from the builder stage
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Copy the pre-built virtual environment from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application source
COPY domain_service/ ./domain_service/

# Create a non-root user and switch to it (security best practice)
RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup --no-create-home appuser \
    && chown -R appuser:appgroup /app

USER appuser

# Expose the service port (avoids conflict with Spring Boot's default 8080)
EXPOSE 8081

# Liveness / readiness probe
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8081/health')"

# Start the ASGI server
CMD ["uvicorn", "domain_service.main:app", "--host", "0.0.0.0", "--port", "8081"]
