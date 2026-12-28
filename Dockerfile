FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_BENCHMARK_DATA_DIR=/var/lib/db-performance-lab \
    DB_BENCHMARK_MAX_SCALE_ROWS=1000000
WORKDIR /app
COPY benchmark/requirements.txt benchmark/requirements-api.txt /app/benchmark/
RUN pip install --no-cache-dir -r /app/benchmark/requirements.txt -r /app/benchmark/requirements-api.txt \
    && mkdir -p /var/lib/db-performance-lab \
    && chown -R 10001:10001 /var/lib/db-performance-lab
COPY benchmark /app/benchmark
VOLUME ["/var/lib/db-performance-lab"]
EXPOSE 8000
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"
CMD ["uvicorn","benchmark.api:app","--host","0.0.0.0","--port","8000"]
