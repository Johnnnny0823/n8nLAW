FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-chi-tra tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd -u 10001 -m legal && mkdir /data && chown legal:legal /data
RUN groupadd -g 10003 parser && useradd -u 10002 -g 10003 -M parser && mkdir -p /run/legal-parser && chown 10002:10003 /run/legal-parser && chmod 2770 /run/legal-parser
COPY gateway gateway
COPY frontweb frontweb
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app DATABASE_PATH=/data/legal.db
CMD ["uvicorn", "gateway.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--no-access-log", "--limit-concurrency", "16", "--timeout-keep-alive", "5"]
