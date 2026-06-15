"""OpenAI-powered resume extraction — the brain of the app.

Sends resume text to OpenAI and receives data matching the `ResumeData` Pydantic
model exactly, using Structured Outputs (`chat.completions.parse`). This removes
fragile text parsing: the SDK validates the response against our schema.
"""

from openai import OpenAI

from app.config import settings
from app.models import ResumeData
from app.utils.logger import logger

# Keep prompt size predictable; resumes are short, so this is generous.
_MAX_CHARS = 15_000

_SYSTEM_PROMPT = """\
You are an expert resume parser. Extract the candidate's information from the \
resume text into the required structured format.

Rules:
- Extract contact info (name, email, phone, location), a professional summary, \
all work experiences, all education entries, skills, and certifications.
- For each work experience, capture company, role, duration, and the \
responsibilities as a list of concise bullet strings.
- Separate skills into technical skills and soft skills.
- Do NOT invent or guess data. If a field is not present in the resume, leave it \
null or as an empty list.
- Preserve phone numbers and emails exactly as written in the resume.
"""


class LLMServiceError(Exception):
    """Raised when the OpenAI call fails so the API layer can return a 502."""


# A module-level client is created lazily so importing this module never fails
# just because a key is missing (useful for tests that mock the call).
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """Return a cached OpenAI client built from settings."""
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def extract_resume_data(resume_text: str) -> ResumeData:
    """Turn raw resume text into a validated `ResumeData` object via OpenAI.

    Args:
        resume_text: Plain text extracted from the resume file.

    Returns:
        A populated `ResumeData` instance.

    Raises:
        LLMServiceError: If the OpenAI call fails or returns no parsed content.
    """
    text = resume_text.strip()
    if len(text) > _MAX_CHARS:
        logger.warning(
            "Resume text is {} chars; truncating to {}.", len(text), _MAX_CHARS
        )
        text = text[:_MAX_CHARS]

    logger.info("Calling OpenAI model '{}' for resume extraction.", settings.openai_model)
    try:
        completion = _get_client().chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            response_format=ResumeData,
        )
    except Exception as exc:  # noqa: BLE001 — surface any SDK/network error uniformly
        logger.error("OpenAI extraction failed: {}", exc)
        raise LLMServiceError(f"AI extraction failed: {exc}") from exc

    parsed = completion.choices[0].message.parsed
    if parsed is None:
        logger.error("OpenAI returned no parsed content (possible refusal).")
        raise LLMServiceError("AI returned no structured data.")

    logger.info("OpenAI extraction succeeded.")
    return parsed


if __name__ == "__main__":
    # Manual smoke test:  python -m app.services.llm_service
    sample = """
    Jane Doe
    San Francisco, CA | jane.doe@example.com | (555) 123-4567

    Summary
    Senior software engineer with 8 years building web platforms.

    Experience
    Acme Corp — Senior Engineer (2020–Present)
    - Led migration to microservices
    - Mentored 5 junior engineers

    Education
    B.S. Computer Science, UC Berkeley, 2015

    Skills: Python, FastAPI, PostgreSQL, leadership, communication

    Certifications: AWS Certified Solutions Architect
    """
    result = extract_resume_data(sample)
    print(result.model_dump_json(indent=2))
