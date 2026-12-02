FROM ghcr.io/astral-sh/uv:python3.11-trixie-slim

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"

WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

# Install application
COPY src/ ./src/

RUN uv sync --locked --no-dev --no-editable

# Prepare mount points
RUN mkdir -p /media /models

# Keep container running for docker exec
CMD ["sleep", "infinity"]