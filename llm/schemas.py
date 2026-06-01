from pydantic import BaseModel, Field


class ClassificationSchema(BaseModel):

    sentiment: str = Field(
        description="positive neutral or negative"
    )

    urgency: int = Field(
        ge=1,
        le=10
    )

    intent: str

    category: str

    spam_probability: float

    language: str

    priority_label: str

    escalation_required: bool

    confidence_score: float = Field(
        ge=0,
        le=1
    )

    reasoning: str


class DraftSchema(BaseModel):

    subject: str

    reply: str

    tone: str

    confidence_score: float = Field(
        ge=0,
        le=1
    )