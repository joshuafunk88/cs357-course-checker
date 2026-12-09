FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY config.json assumed_prereqs.json ./
COPY data/demo ./data/demo
ENV PYTHONPATH=/app/src
# Default: the offline demo (no model needed). For real use, mount your files and point --host at Ollama in config.json.
ENTRYPOINT ["python", "src/cli.py"]
CMD ["--workbook", "data/demo/demo_workbook.xlsx", "--chunks", "data/demo/demo_chunks.jsonl", "--out", "/tmp/out", "--mock"]
