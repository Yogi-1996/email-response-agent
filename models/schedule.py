from pydantic import BaseModel
from datetime import datetime


class ScheduleObject(BaseModel):
    send_time: datetime

    priority: str

    queue_status: str
    # queued / waiting_approval / scheduled / blocked

    retry_count: int = 0

    dispatch_channel: str = "email"

    requires_human_approval: bool = True