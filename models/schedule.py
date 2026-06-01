from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ScheduleObject(BaseModel):

    scheduled_at: datetime        # when the schedule decision was made
    send_time: datetime           # when the email should go out

    priority: str                 # normalized lowercase: critical/high/medium/low

    queue_status: str
    # queued            → approved, waiting for send_time
    # waiting_approval  → draft needs human review before queuing
    # blocked           → spam / low-confidence, do not send

    requires_human_approval: bool

    retry_count: int = 0

    dispatch_channel: str = "email"

    reviewer_notes: Optional[str] = None