from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Any, Optional
from uuid import UUID
import re

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^[\d\s\-+()]{7,20}$")

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    history: Optional[List[Dict[str, Any]]] = Field(default=None, max_length=50)
    already_shown: Optional[List[str]] = Field(default=None)
    client_id: Optional[UUID] = None

    @field_validator("history", mode="before")
    @classmethod
    def _v_history(cls, v):
        """Keep follow-up chat, but drop system/tool roles and oversized payloads."""
        if v is None:
            return None
        if not isinstance(v, list):
            return []
        out = []
        for item in v[:50]:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role") or "").lower().strip()
            if role in ("bot", "ai"):
                role = "assistant"
            if role not in ("user", "assistant"):
                continue
            content = item.get("content")
            if not isinstance(content, str) or not content.strip():
                continue
            out.append({"role": role, "content": content[:1000]})
        return out

class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []
    cached: bool = False

class LeadCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=100)
    treatment: Optional[str] = Field(default=None, max_length=100)
    preferred_time: Optional[str] = Field(default=None, max_length=100)
    patient_type: Optional[str] = Field(default=None, max_length=200)
    note: Optional[str] = Field(default=None, max_length=500) # NEW FIELD
    consent_given: bool = Field(..., description="Must be true to capture lead")

    @field_validator("phone")
    @classmethod
    def _v_phone(cls, v):
        if v is None or v.strip() == "": return None
        digits = re.sub(r"\D", "", v)
        if not (7 <= len(digits) <= 15 and PHONE_RE.match(v.strip())):
            raise ValueError("Invalid phone format")
        return v.strip()[:50]

    @field_validator("email")
    @classmethod
    def _v_email(cls, v):
        if v is None or v.strip() == "": return None
        if not EMAIL_RE.match(v.strip()):
            raise ValueError("Invalid email format")
        return v.strip()[:100]

    @field_validator("name")
    @classmethod
    def _v_name(cls, v):
        if not v.strip(): raise ValueError("Name required")
        return v.strip()[:100]

class LeadResponse(BaseModel):
    status: str
    lead_id: UUID

class FeedbackCreate(BaseModel):
    query: str = Field(..., max_length=1000)
    response: str = Field(..., max_length=5000)
    rating: int = Field(..., ge=-1, le=1)

class BrandingResponse(BaseModel):
    client_name: str
    primary_color: str
    accent_color: str
    logo_url: Optional[str]
    booking_url: str
    locations: List[Dict[str, Any]]