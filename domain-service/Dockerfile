# ============================================================
# Stage 1 – builder
# Install all Python dependencies into an isolated virtual
# environment so only the venv (not pip/wheel caches) is
# copied to the final image.
# ============================================================
FROM python:3.12-slim AS builder

# Keeps Python from generating .pyc files and enables stdout/stderr
# to be flushed immediately (useful for container log drivers).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Copy only the dependency manifest first to leverage Docker layer cache:
# the expensive pip install step is re-run only when requirements.txt changes.
COPY requirements.txt .

# Create a virtual environment and install dependencies into it.
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip --no-cache-dir && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ============================================================
# Stage 2 – runtime
# Minimal image: only the venv and application source are
# present; build tools and pip are not included.
# ============================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # Make the venv's binaries take precedence over the system Python.
    PATH="/opt/venv/bin:$PATH" \
    # Default value; override at runtime with -e TRANSFER_THRESHOLD=<n>
    TRANSFER_THRESHOLD=1000

# Create a non-root user and group for security.
RUN groupadd --system appgroup && \
    useradd --system --gid appgroup --no-create-home appuser

WORKDIR /app

# Copy the pre-built virtual environment from the builder stage.
COPY --from=builder /opt/venv /opt/venv

# Copy application source code.
COPY domain_service/ ./domain_service/

# Transfer ownership to the non-root user.
RUN chown -R appuser:appgroup /app

# Switch to the non-root user for all subsequent instructions
# and at container runtime.
USER appuser

# Expose the service port (8081 avoids conflict with Spring Boot's default 8080).
EXPOSE 8081

# Docker health check – polls the /health endpoint every 30 s.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8081/health')" || exit 1

# Start the ASGI server.
CMD ["uvicorn", "domain_service.main:app", "--host", "0.0.0.0", "--port", "8081"]
