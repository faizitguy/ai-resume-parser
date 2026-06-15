"""API tests using FastAPI's TestClient. The OpenAI call is mocked so these
tests need no network access or API key."""

import io

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.models import ContactInfo, ResumeData


@pytest.fixture
def client():
    """A TestClient used as a context manager so startup (init_db) runs."""
    with TestClient(app) as test_client:
        yield test_client


def _make_docx_bytes(text: str) -> bytes:
    document = Document()
    document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_upload_rejects_txt_file(client):
    """A .txt upload should be a clean 400, not a crash."""
    resp = client.post(
        "/api/upload",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_get_unknown_id_returns_404(client):
    resp = client.get("/api/resume/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Resume not found."


def test_upload_and_fetch_roundtrip(client, monkeypatch):
    """A successful upload (with the LLM mocked) is retrievable by its id."""
    fake = ResumeData(contact=ContactInfo(name="Jane Doe", email="jane@x.com"))
    # Patch where main.py looked the name up.
    monkeypatch.setattr("app.main.extract_resume_data", lambda _text: fake)

    docx_bytes = _make_docx_bytes("Jane Doe — Software Engineer")
    resp = client.post(
        "/api/upload",
        files={
            "file": (
                "resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["data"]["contact"]["name"] == "Jane Doe"
    document_id = body["document_id"]

    fetched = client.get(f"/api/resume/{document_id}")
    assert fetched.status_code == 200
    assert fetched.json()["data"]["contact"]["email"] == "jane@x.com"
