# Build from the repository root:
#   docker build -f services/api/Dockerfile -t linktoclip-api .
#   docker run --rm -p 8787:8787 linktoclip-api
#
# The image contains FFmpeg and serves both the JSON API and the web app.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/data \
    LTC_WORK_DIR=/data/jobs

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/app

COPY services/api/requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip && pip install -r /tmp/requirements.txt

# Only the parts the API actually needs: no Android, no Qt.
COPY apps/desktop/src ./apps/desktop/src
COPY services/api ./services/api
COPY apps/web ./apps/web

RUN mkdir -p /data/jobs

EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8787/api/health', timeout=4)"

WORKDIR /srv/app/services/api

CMD ["uvicorn", "ltc_api.main:app", "--host", "0.0.0.0", "--port", "8787", "--proxy-headers", "--forwarded-allow-ips", "*"]
