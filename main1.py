import logging
from pathlib import Path
from models.workflow import WorkflowState
from services.classifier_service import ClassifierService
from services.context_service import ContextService
from services.draft_service import DraftService
from services.parser_service import EmailParserService


SUPPORTED_EXTENSIONS = {".eml", ".txt"}
context_service = ContextService()

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("agent.log"),
        logging.StreamHandler()
    ]
)


def run_workflow(file_path: str) -> WorkflowState:
    # 1. Parsing FIRST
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

    logging.info("STEP 1: Parsing email")
    logging.info(f"Sender: {email.sender}")
    logging.info(f"Email Body: {email.body}")

    logging.debug(f"Raw Email: {email}")

    # 2. CLASSIFYING
    classification = ClassifierService.classify(email_body=email.body)
    workflow.classification = classification

    logging.info("STEP 2: Classification done")
    logging.info(f"Category: {classification.category}")
    logging.info(f"Note: {classification.notes}")

    logging.debug(f"Raw Classification: {classification}")

    # 3. CONTEXT 
    context = context_service.build_context(
        query=email.body,
        sender=email.sender,
        category=classification.category
    )

    logging.info("STEP 3: Fetching context")
    logging.info(f"Historical_Interactions: {context.historical_interactions}")
    logging.debug(f"Raw context: {context}")

    workflow.context = context
    workflow.current_stage = "context_loaded"

    # 4. DRAFT
    draft = DraftService.generate_reply(
        email_body=email.body,
        classification=classification,
        context=context
    )
    logging.info("STEP 4: Generating draft")
    logging.info(f"generated_reply: {draft.generated_reply}")
    logging.debug(f"Raw draft: {draft}")

    workflow.draft = draft
    workflow.current_stage = "draft_generated"

    logging.info("STEP 5: Workflow completed")

    return workflow


def process_folder(folder_path: str):
    folder = Path(folder_path)

    if not folder.exists() or not folder.is_dir():
        print("Invalid folder")
        return []

    processed = []
    failed = []
    unsupported = []

    for file in folder.iterdir():

        if not file.is_file():
            continue

        if file.suffix.lower() not in SUPPORTED_EXTENSIONS:
            unsupported.append(file.name)
            print(f"[SKIPPED] {file.name}")
            continue

        try:
            print(f"\n[PROCESSING] {file.name}")

            result = run_workflow(str(file))
            context_service.store_workflow(result)
            print(f"result storing in workflow:{result}")
            processed.append(result)

            print("\nEMAIL:", result.email.subject)
            print("CATEGORY:", result.classification.category)
            print("CONTEXT:", result.context.historical_interactions)
            print("PREVIOUS REPLIES:", result.context.previous_replies)
            print("DRAFT:", result.draft.generated_reply)

            print(f"[SUCCESS] {file.name}")

        except Exception as e:
            failed.append(file.name)
            print(f"[FAILED] {file.name} -> {e}")

    print("\nSUMMARY")
    print("Processed:", len(processed))
    print("Failed:", len(failed))
    print("Unsupported:", len(unsupported))

    return processed


if __name__ == "__main__":
    #results = process_folder(r"D:\Learning\AI\email_agent\EmailS")
    results = process_folder(r"D:\Learning\AI\email_agent\FollowupEmails")

    if results:
        print(results[0].model_dump_json(indent=4))