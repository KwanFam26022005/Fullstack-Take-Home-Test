FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home worker && mkdir data && chown worker data
COPY source.py indexer.py main.py ask.py prompt.txt ./
USER worker
CMD ["python","main.py"]
