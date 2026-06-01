from pydantic import BaseModel
from typing import Dict, List
from datetime import datetime


class PreviousReply(BaseModel):
    timestamp: datetime
    reply_body: str


class CustomerMetadata(BaseModel):
    customer_id: str
    customer_name: str
    email: str
    tier: str
    region: str


class ContextObject(BaseModel):
    historical_interactions: List[str] = []

    customer_metadata: CustomerMetadata

    previous_replies: List[PreviousReply] = []

    sentiment_history: List[str] = []

    unresolved_issues: List[str] = []

    internal_notes: List[str] = []