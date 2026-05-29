from pydantic import BaseModel
from typing import Optional

from models.email import EmailObject
from models.classification import ClassificationObject
from models.context import ContextObject
from models.draft import DraftObject
from models.schedule import ScheduleObject


class WorkflowState(BaseModel):

    email: EmailObject

    classification: Optional[ClassificationObject] = None

    context: Optional[ContextObject] = None

    draft: Optional[DraftObject] = None

    schedule: Optional[ScheduleObject] = None

    current_stage: str

    validation_passed: bool = False

    human_approved: bool = False

    workflow_completed: bool = False