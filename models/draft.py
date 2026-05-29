from pydantic import BaseModel
from typing import Optional


class DraftObject(BaseModel):
    generated_reply: str

    confidence_score: float

    tone: str

    approval_status: str  # pending / approved / rejected

    generated_by: str  # model name

    personalization_applied: bool

    hallucination_risk_score: float

    reviewer_notes: Optional[str] = None