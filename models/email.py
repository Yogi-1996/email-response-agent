from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import List, Optional
from uuid import uuid4


class Attachment(BaseModel):
    file_name: str
    file_type: str
    file_size_kb: float


class EmailObject(BaseModel):
    id: str = str(uuid4())

    sender: EmailStr
    recipients: List[EmailStr]

    subject: str
    body: str

    timestamp: datetime

    thread_id: str

    attachments: Optional[List[Attachment]] = []

    source_type: str  # .eml / .txt

    raw_content: Optional[str] = None