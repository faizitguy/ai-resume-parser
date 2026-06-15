"""FastAPI application exposing the two resume-parser endpoints.

Route handlers stay thin: they validate input, delegate to the parser / LLM /
database services, and map failures to clean HTTP status codes. No stack traces
ever reach the client; full details are logged server-side.
"""

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import get_resume, init_db, save_resume
from app.models import ErrorResponse, ResumeRecord, UploadResponse
from app.services.llm_service import LLMServiceError, extract_resume_data
from app.services.parser import extract_text
from app.utils.logger import logger

# Upload constraints.
_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}
_MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
_UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize the database (and ensure dirs) before serving requests."""
    init_db()
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Resume Parser API is ready.")
    yield


app = FastAPI(
    title="Resume Parser API",
    version="1.0.0",
    description="Extract structured data from PDF/DOCX resumes using OpenAI.",
    lifespan=lifespan,
)

# Allow the local Streamlit UI to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Simple liveness check."""
    return {"status": "ok"}


def _extension_of(filename: str) -> str:
    """Return the lowercased file extension including the dot ('' if none)."""
    name = (filename or "").lower()
    return "." + name.rsplit(".", 1)[-1] if "." in name else ""


@app.post(
    "/api/upload",
    response_model=UploadResponse,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    tags=["resume"],
)
async def upload_resume(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a resume, extract structured data, persist it, and return it."""
    ext = _extension_of(file.filename or "")
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext or file.filename}'. "
            "Please upload a PDF or DOCX file.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(file_bytes) > _MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File too large. Maximum size is 5 MB.",
        )

    document_id = str(uuid.uuid4())

    # Persist the raw upload under a unique, collision-free name.
    safe_name = f"{document_id}{ext}"
    try:
        (_UPLOAD_DIR / safe_name).write_bytes(file_bytes)
    except OSError as exc:
        logger.error("Failed to save upload {}: {}", file.filename, exc)
        raise HTTPException(status_code=500, detail="Could not store the upload.")

    # Extract text (bad/empty files -> 422).
    try:
        text = extract_text(file.filename or safe_name, file_bytes)
    except ValueError as exc:
        logger.warning("Text extraction rejected {}: {}", file.filename, exc)
        raise HTTPException(status_code=422, detail=str(exc))

    # Run the LLM extraction (AI failure -> 502).
    try:
        data = extract_resume_data(text)
    except LLMServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:  # noqa: BLE001 — never leak internals to the client
        logger.exception("Unexpected error during extraction: {}", exc)
        raise HTTPException(status_code=500, detail="Internal server error.")

    save_resume(document_id, file.filename or safe_name, data)

    return UploadResponse(
        document_id=document_id,
        filename=file.filename or safe_name,
        status="success",
        data=data,
    )


@app.get(
    "/api/resume/{document_id}",
    response_model=ResumeRecord,
    responses={404: {"model": ErrorResponse}},
    tags=["resume"],
)
def fetch_resume(document_id: str) -> ResumeRecord:
    """Return a previously parsed resume by its document id (404 if missing)."""
    record = get_resume(document_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return record


# Serve the built React frontend (if present) at the root, as a single-page app.
# Mounted last so it never shadows the API routes above. In development, run the
# Vite dev server instead (it proxies /api here).
_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")
    logger.info("Serving frontend from {}", _FRONTEND_DIST)
