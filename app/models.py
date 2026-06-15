"""Pydantic v2 data models — the shared contract across the whole app.

The LLM, the database, the API, and the UI all agree on these shapes.
`ResumeData` is the structured result the LLM must return; the request/response
wrappers describe what the API endpoints hand back. No business logic lives here.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """A candidate's contact details. Any field may be missing on a resume."""

    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None


class WorkExperience(BaseModel):
    """A single job entry from the work-history section."""

    company: Optional[str] = None
    role: Optional[str] = None
    duration: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)


class Education(BaseModel):
    """A single education entry."""

    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[str] = None


class ResumeData(BaseModel):
    """The full structured extraction produced by the LLM from a resume.

    Every field is optional / defaults to empty because a real resume may omit
    any section. This is what `client.chat.completions.parse` returns.
    """

    contact: ContactInfo = Field(default_factory=ContactInfo)
    professional_summary: Optional[str] = None
    work_experience: List[WorkExperience] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    skills_technical: List[str] = Field(default_factory=list)
    skills_soft: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)


class UploadResponse(BaseModel):
    """Body returned by `POST /api/upload`."""

    document_id: str
    filename: str
    status: str
    data: ResumeData


class ResumeRecord(BaseModel):
    """Body returned by `GET /api/resume/{document_id}` (a stored record)."""

    document_id: str
    filename: str
    status: str
    data: ResumeData
    created_at: datetime


class ErrorResponse(BaseModel):
    """Standard error body for non-2xx responses."""

    detail: str
