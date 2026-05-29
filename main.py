from services.parser_service import EmailParserService
from services.classifier_service import ClassifierService
from services.context_service import ContextService
from services.draft_service import DraftService
from services.validation_service import ValidationService
from services.scheduler_service import SchedulerService

from models.workflow import WorkflowState


def run_workflow(raw_email: str):

    # STEP 1 — Parse
    email = EmailParserService.parse_txt(raw_email)

    workflow = WorkflowState(
        email=email,
        current_stage="parsed"
    )

    # STEP 2 — Classification
    classification = ClassifierService.classify(email.body)

    workflow.classification = classification
    workflow.current_stage = "classified"

    # STEP 3 — Context Retrieval
    context = ContextService.fetch_context(email.sender)

    workflow.context = context
    workflow.current_stage = "context_loaded"

    # STEP 4 — Draft Generation
    draft = DraftService.generate_reply(email.body)

    workflow.draft = draft
    workflow.current_stage = "draft_generated"

    # STEP 5 — Validation
    validation_result = ValidationService.validate_draft(draft)

    workflow.validation_passed = validation_result
    workflow.current_stage = "validated"

    # STEP 6 — Scheduling
    schedule = SchedulerService.schedule(
        classification.priority_label
    )

    workflow.schedule = schedule
    workflow.current_stage = "scheduled"

    return workflow


if __name__ == "__main__":

    sample_email = """
                    URGENT:
                    My production server is down.
                    Need immediate assistance.
                    """

    result = run_workflow(sample_email)

    print(result.model_dump_json(indent=4))