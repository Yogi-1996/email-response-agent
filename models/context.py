from pydantic import BaseModel
from typing import List, Dict, Optional


class PreviousReply(BaseModel):
    timestamp: str
    reply_body: str


class CustomerMetadata(BaseModel):
    customer_id: str
    customer_name: str
    tier: str
    region: str


class ContextObject(BaseModel):
    historical_interactions: List[str]

    customer_metadata: CustomerMetadata

    previous_replies: List[PreviousReply]

    sentiment_history: List[str]

    unresolved_issues: Optional[List[str]] = []

    internal_notes: Optional[List[str]] = []