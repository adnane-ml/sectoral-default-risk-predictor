# ── Base image ──────────────────────────────────────────
FROM python:3.11-slim

# ── Working directory ────────────────────────────────────
WORKDIR /app

# ── System dependencies ──────────────────────────────────
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# ── Python dependencies ──────────────────────────────────
# Copy requirements first (cache optimization)
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
# ── Copy project files ───────────────────────────────────
COPY api/          ./api/
COPY src/          ./src/
COPY models/       ./models/
COPY .env.example  ./.env

# ── Expose port ──────────────────────────────────────────
EXPOSE 8000

# ── Start command ─────────────────────────────────────────
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]