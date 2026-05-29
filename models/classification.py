from pydantic import BaseModel
from typing import Optional


class ClassificationObject(BaseModel):
    sentiment: str
    urgency: int  # 1-10
    intent: str
    category: str

    spam_probability: float

    language: str

    priority_label: str  # low / medium / high / critical

    confidence_score: float

    escalation_required: bool = False

    notes: Optional[str] = None