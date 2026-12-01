FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt \
    && addgroup --system app && adduser --system --ingroup app app
COPY pyproject.toml .
COPY aquapulse ./aquapulse
RUN pip install --no-deps .

USER app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os; from urllib.request import urlopen; urlopen('http://127.0.0.1:' + os.getenv('PORT', '8080') + '/healthz', timeout=2)"
CMD ["sh", "-c", "exec gunicorn --bind=0.0.0.0:${PORT:-8080} --workers=2 --threads=4 --access-logfile=- --error-logfile=- aquapulse.app:app"]
