FROM python:3.11-slim

# System deps for OCR and Camelot
RUN apt-get update && apt-get install -y --no-install-recommends \
    poppler-utils \
    tesseract-ocr \
    libxml2-dev \
    libxslt-dev \
    ghostscript \
    build-essential \
    pkg-config \
    poppler-utils \
    libgl1 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

# Copy requirements and install
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copy app
COPY app ./app
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create output folder
RUN mkdir -p /workspace/output /workspace/data

ENV PYTHONPATH=/workspace

ENTRYPOINT ["/entrypoint.sh"]