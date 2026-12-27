FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LEDGER_HOME=/app/state
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 -m planner && mkdir state && chown planner state
COPY app.py data.py forecast.py inventory.py monitor.py pipeline.py registry.py service.py replay.py demo.gz demo.sha256 ./
COPY web ./web
COPY docs/confirmation.json docs/sensitivity.json ./docs/
USER planner
EXPOSE 8000
HEALTHCHECK --interval=15s --start-period=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/ready',timeout=3)"
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000","--limit-concurrency","64"]
