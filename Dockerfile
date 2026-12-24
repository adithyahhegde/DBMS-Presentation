FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY benchmark/requirements.txt benchmark/requirements-api.txt /app/benchmark/
RUN pip install --no-cache-dir -r /app/benchmark/requirements.txt -r /app/benchmark/requirements-api.txt
COPY benchmark /app/benchmark
EXPOSE 8000
CMD ["uvicorn","benchmark.api:app","--host","0.0.0.0","--port","8000"]
