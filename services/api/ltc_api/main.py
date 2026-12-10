"""FastAPI application: JSON API + the static web app.

Run locally:
    pip install -r services/api/requirements.txt
    uvicorn ltc_api.main:app --reload --port 8787     (from services/api)

Docker (build context = repository root):
    docker build -f services/api/Dockerfile -t linktoclip-api .
    docker run -p 8787:8787 linktoclip-api
"""

from __future__ import annotations

import mimetypes
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ltc_api import __version__, paths
from ltc_api.analyze import AnalysisError, analyze
from ltc_api.jobs import store

mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("text/javascript", ".js")

ALLOWED_ORIGINS = [origin.strip() for origin in os.environ.get("LTC_CORS_ORIGINS", "*").split(",")]
RATE_WINDOW = int(os.environ.get("LTC_RATE_WINDOW", "3600"))
RATE_ANALYZE = int(os.environ.get("LTC_RATE_ANALYZE", "60"))
RATE_DOWNLOAD = int(os.environ.get("LTC_RATE_DOWNLOAD", "20"))
TRUST_PROXY = os.environ.get("LTC_TRUST_PROXY", "0") == "1"

app = FastAPI(
    title="LinkToClip API",
    version=__version__,
    description="تحليل وتنزيل الوسائط العامة — تستخدمه نسخة الويب وتطبيق الآيفون.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    return response


# --------------------------------------------------------------- rate limit
_rate_lock = threading.Lock()
_rate_hits: dict[str, dict[str, deque]] = defaultdict(lambda: defaultdict(deque))


def _client_ip(request: Request) -> str:
    if TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for") or ""
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_rate(request: Request, bucket: str, limit: int) -> None:
    if limit <= 0:
        return
    key = f"{_client_ip(request)}:{bucket}"
    now = time.time()
    with _rate_lock:
        hits = _rate_hits[key][bucket]
        while hits and now - hits[0] > RATE_WINDOW:
            hits.popleft()
        if len(hits) >= limit:
            retry = int(RATE_WINDOW - (now - hits[0])) + 1
            raise HTTPException(
                status_code=429,
                detail="تجاوزت عدد الطلبات المسموح. حاول بعد قليل.",
                headers={"Retry-After": str(retry)},
            )
        hits.append(now)


# --------------------------------------------------------------- schemas
class AnalyzeBody(BaseModel):
    url: str = Field(min_length=3, max_length=2048)


class DownloadBody(BaseModel):
    url: str = Field(min_length=3, max_length=2048)
    mode: str = Field(default="video", pattern="^(video|audio)$")
    quality: str = Field(default="best", max_length=32)
    items: list[int] | None = None


# --------------------------------------------------------------- API
@app.get("/api/health")
def health() -> dict:
    from app.paths import ffmpeg_available, ffmpeg_path

    try:
        import yt_dlp

        ytdlp_version = getattr(yt_dlp.version, "__version__", "unknown")
    except Exception:  # noqa: BLE001
        ytdlp_version = None

    return {
        "status": "ok",
        "version": __version__,
        "ffmpeg": ffmpeg_available(),
        "ffmpeg_path": ffmpeg_path(),
        "yt_dlp": ytdlp_version,
    }


@app.get("/api/platforms")
def platforms() -> dict:
    from app.extraction.registry import PROVIDERS

    return {
        "platforms": [
            {
                "key": provider.key,
                "name": provider.display_name,
                "video": provider.supports_video,
                "audio": provider.supports_audio,
                "playlist": provider.supports_playlist,
            }
            for provider in PROVIDERS
        ]
    }


@app.post("/api/analyze")
def api_analyze(body: AnalyzeBody, request: Request) -> dict:
    _check_rate(request, "analyze", RATE_ANALYZE)
    try:
        return analyze(body.url)
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/download")
def api_download(body: DownloadBody, request: Request) -> dict:
    _check_rate(request, "download", RATE_DOWNLOAD)
    try:
        job = store.create(body.url, body.mode, body.quality, body.items)
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return job.snapshot()


@app.get("/api/jobs/{job_id}")
def api_job(job_id: str) -> dict:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة أو انتهت صلاحيتها.")
    return job.snapshot()


@app.post("/api/jobs/{job_id}/cancel")
def api_cancel(job_id: str) -> dict:
    if not store.cancel(job_id):
        raise HTTPException(status_code=404, detail="المهمة غير موجودة.")
    return {"cancelled": True}


@app.get("/api/jobs/{job_id}/file")
def api_file(job_id: str):
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة أو انتهت صلاحيتها.")
    if job.status != "done" or not job.file_path:
        raise HTTPException(status_code=409, detail="الملف ليس جاهزًا بعد.")
    path = Path(job.file_path)
    if not path.is_file():
        raise HTTPException(status_code=410, detail="انتهت صلاحية الملف، أعد التحميل.")
    return FileResponse(
        path,
        filename=job.filename or path.name,
        media_type="application/octet-stream",
        headers={"Cache-Control": "no-store"},
    )


@app.exception_handler(AnalysisError)
def _analysis_error_handler(_request: Request, exc: AnalysisError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# --------------------------------------------------------------- web app
WEB_DIR = paths.WEB_DIR
if (WEB_DIR / "index.html").is_file():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


def main() -> None:
    import uvicorn

    uvicorn.run(
        "ltc_api.main:app",
        host=os.environ.get("LTC_HOST", "0.0.0.0"),
        port=int(os.environ.get("LTC_PORT", "8787")),
        proxy_headers=TRUST_PROXY,
    )


if __name__ == "__main__":
    main()
