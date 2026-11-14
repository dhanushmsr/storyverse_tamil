FROM python:3.11-slim

# Install system dependencies including FFmpeg and fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-noto-cjk \
    fonts-noto-extra \
    fonts-taml \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency specifications
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Expose FastAPI port
EXPOSE 8000

ENV PYTHONUNBUFFERED=1

# Run FastAPI app and persistent background scheduler
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

