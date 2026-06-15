"""Streamlit UI for the Resume Parser.

A single-page app: upload a PDF/DOCX resume, click Extract, and see the parsed
result in clean cards. It talks to the FastAPI backend over HTTP and never does
any parsing itself.
"""

import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
UPLOAD_ENDPOINT = f"{API_BASE_URL}/api/upload"
REQUEST_TIMEOUT = 120  # seconds — the LLM call can take a little while

st.set_page_config(page_title="Resume Parser", page_icon="📄", layout="centered")


def _render_results(data: dict, document_id: str) -> None:
    """Render the extracted resume data in titled sections."""
    contact = data.get("contact") or {}

    st.subheader("👤 Contact")
    c1, c2 = st.columns(2)
    c1.markdown(f"**Name:** {contact.get('name') or '—'}")
    c1.markdown(f"**Email:** {contact.get('email') or '—'}")
    c2.markdown(f"**Phone:** {contact.get('phone') or '—'}")
    c2.markdown(f"**Location:** {contact.get('location') or '—'}")

    summary = data.get("professional_summary")
    if summary:
        st.subheader("📝 Professional Summary")
        st.write(summary)

    work = data.get("work_experience") or []
    if work:
        st.subheader("💼 Work Experience")
        for job in work:
            role = job.get("role") or "Role"
            company = job.get("company") or "Company"
            duration = job.get("duration") or ""
            with st.expander(f"{role} @ {company}  ·  {duration}".strip(" ·")):
                for bullet in job.get("responsibilities") or []:
                    st.markdown(f"- {bullet}")

    education = data.get("education") or []
    if education:
        st.subheader("🎓 Education")
        for edu in education:
            degree = edu.get("degree") or "—"
            institution = edu.get("institution") or "—"
            year = edu.get("year") or ""
            st.markdown(f"**{degree}**, {institution} {f'({year})' if year else ''}")

    tech = data.get("skills_technical") or []
    soft = data.get("skills_soft") or []
    if tech or soft:
        st.subheader("🛠️ Skills")
        if tech:
            st.markdown("**Technical:** " + ", ".join(tech))
        if soft:
            st.markdown("**Soft:** " + ", ".join(soft))

    certs = data.get("certifications") or []
    if certs:
        st.subheader("📜 Certifications")
        for cert in certs:
            st.markdown(f"- {cert}")

    st.divider()
    st.caption(
        f"Document ID: `{document_id}` — re-fetch any time via "
        f"`GET {API_BASE_URL}/api/resume/{document_id}`"
    )


def main() -> None:
    st.title("📄 Resume Parser")
    st.write(
        "Upload a resume (PDF or DOCX) and let AI extract the key information "
        "into clean, structured data."
    )

    uploaded = st.file_uploader("Choose a resume", type=["pdf", "docx"])
    extract = st.button("Extract", type="primary", disabled=uploaded is None)

    if extract and uploaded is not None:
        with st.spinner("Extracting… this takes a few seconds."):
            try:
                response = requests.post(
                    UPLOAD_ENDPOINT,
                    files={
                        "file": (uploaded.name, uploaded.getvalue(), uploaded.type)
                    },
                    timeout=REQUEST_TIMEOUT,
                )
            except requests.RequestException as exc:
                st.error(
                    f"Could not reach the API at {API_BASE_URL}. "
                    f"Is the backend running? ({exc})"
                )
                return

        if response.status_code == 200:
            body = response.json()
            st.success("Done! Here's what we found.")
            _render_results(body["data"], body["document_id"])
        else:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            st.error(f"Extraction failed ({response.status_code}): {detail}")

    st.divider()
    st.caption("Resume Parser POC · Streamlit + FastAPI + OpenAI + SQLite")


if __name__ == "__main__":
    main()
