from pathlib import Path

from models.workflow import WorkflowState
from services.classifier_service import ClassifierService
from services.context_service import ContextService
from services.draft_service import DraftService
from services.parser_service import EmailParserService
from services.scheduler_service import SchedulerService
from services.validation_service import ValidationService


SUPPORTED_EXTENSIONS = {".eml", ".txt"}


def run_workflow(file_path: str) -> WorkflowState:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".eml":
        email = EmailParserService.parse_eml(str(path))

    elif extension == ".txt":
        with open(path, "r", encoding="utf-8") as fp:
            content = fp.read()

        email = EmailParserService.parse_txt(content)

    else:
        raise ValueError(f"Unsupported extension: {extension}")

    workflow = WorkflowState(
        email=email,
        current_stage="parsed"
    )

    classification = ClassifierService.classify(email.body)
    workflow.classification = classification
    workflow.current_stage = "classified"

    draft = DraftService.generate_reply(email.body, classification)
    workflow.draft = draft
    workflow.current_stage = "draft_generated"

    return workflow


def process_folder(folder_path: str):
    folder = Path(folder_path)

    if not folder.exists():
        print(f"Folder does not exist: {folder}")
        return

    if not folder.is_dir():
        print(f"Not a directory: {folder}")
        return

    processed = []
    failed = []
    unsupported = []

    for file in folder.iterdir():
        if not file.is_file():
            continue

        extension = file.suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            unsupported.append(file.name)
            print(f"[SKIPPED] Unsupported file: {file.name}")
            continue

        try:
            print(f"**********[PROCESSING] {file.name}**********")

            result = run_workflow(str(file))

            processed.append(result)

            print("\n========== EMAIL ==========")
            print(f"Sender    : {result.email.sender}")
            print(f"Subject   : {result.email.subject}")
            print(f"Thread ID : {result.email.thread_id}")

            print("\n========== CLASSIFICATION ==========")
            print(f"Intent     : {result.classification.intent}")
            print(f"Category   : {result.classification.category}")
            print(f"Sentiment  : {result.classification.sentiment}")
            print(f"Urgency    : {result.classification.urgency}")
            print(f"Priority   : {result.classification.priority_label}")
            print(f"Escalation : {result.classification.escalation_required}")

            print("\n========== DRAFT ==========")
            print(result.draft.generated_reply)

            print(f"[SUCCESS] {file.name}")
            
        except Exception as ex:
            failed.append(file.name)

            print(f"[FAILED] {file.name}")
            print(f"Reason: {str(ex)}")

    print("\n========== SUMMARY ==========")
    print(f"Processed   : {len(processed)}")
    print(f"Failed      : {len(failed)}")
    print(f"Unsupported : {len(unsupported)}")



if __name__ == "__main__":
    results = process_folder( r"D:\Learning\AI\email_agent\Emails")

    if results:
        print(results[0].model_dump_json(indent=4))