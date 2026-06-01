import logging
import time
from pathlib import Path

from models.workflow import WorkflowState
from services.classifier_service import ClassifierService
from services.context_service import ContextService
from services.draft_service import DraftService
from services.parser_service import EmailParserService
from services.scheduler_service import SchedulerService


SUPPORTED_EXTENSIONS = {".eml", ".txt"}
context_service = ContextService()

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
# Root logger at DEBUG so our agent logger captures everything.
# Third-party noise (httpcore, httpx, groq, instructor) silenced to WARNING.
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler("agent.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

for noisy_logger in ("httpcore", "httpx", "groq", "instructor", "openai"):
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)

logger = logging.getLogger("agent")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _separator(label: str) -> str:
    return f"{'─' * 20} {label} {'─' * 20}"


# ---------------------------------------------------------------------------
# Core workflow
# ---------------------------------------------------------------------------

def run_workflow(file_path: str) -> WorkflowState:
    path = Path(file_path)
    extension = path.suffix.lower()
    workflow_start = time.perf_counter()

    # ── STEP 1: PARSE ────────────────────────────────────────────────────────
    logger.info(_separator("STEP 1: PARSE"))

    if extension == ".eml":
        email = EmailParserService.parse_eml(str(path))
    elif extension == ".txt":
        with open(path, "r", encoding="utf-8") as fp:
            content = fp.read()
        email = EmailParserService.parse_txt(content)
    else:
        raise ValueError(f"Unsupported file extension: {extension}")

    logger.info(f"File       : {path.name}  ({extension})")
    logger.info(f"Message-ID : {email.thread_id}")
    logger.info(f"From       : {email.sender}")
    logger.info(f"Subject    : {email.subject}")
    logger.info(f"Timestamp  : {email.timestamp}")
    logger.info(f"Has reply  : {'Yes' if getattr(email, 'in_reply_to', None) else 'No'}")
    logger.debug(f"Body preview: {email.body[:200].replace(chr(10), ' ')} ...")

    workflow = WorkflowState(email=email, current_stage="parsed")

    # ── STEP 2: CLASSIFY ─────────────────────────────────────────────────────
    logger.info(_separator("STEP 2: CLASSIFY"))
    t0 = time.perf_counter()

    classification = ClassifierService.classify(email_body=email.body)
    workflow.classification = classification

    elapsed_ms = (time.perf_counter() - t0) * 1000
    logger.info(f"Category   : {classification.category}")
    logger.info(f"Priority   : {classification.priority_label}  |  Urgency: {classification.urgency}/10")
    logger.info(f"Sentiment  : {classification.sentiment}  |  Escalation: {classification.escalation_required}")
    logger.info(f"Confidence : {classification.confidence_score:.2f}  |  Spam prob: {classification.spam_probability:.2f}")
    logger.info(f"Reasoning  : {classification.notes}")
    logger.info(f"LLM latency: {elapsed_ms:.0f} ms")

    # ── STEP 3: CONTEXT ──────────────────────────────────────────────────────
    logger.info(_separator("STEP 3: CONTEXT"))
    t0 = time.perf_counter()

    context = context_service.build_context(
        query=email.body,
        sender=email.sender,
        category=classification.category,
    )
    workflow.context = context
    workflow.current_stage = "context_loaded"

    elapsed_ms = (time.perf_counter() - t0) * 1000
    n_history = len(context.historical_interactions)
    logger.info(f"Historical interactions found : {n_history}")

    if n_history > 0:
        logger.info(f"Sentiment history            : {context.sentiment_history}")
        logger.info(f"Previous replies             : {len(context.previous_replies)}")
        logger.info(f"Unresolved issues            : {len(context.unresolved_issues)}")
        for i, doc in enumerate(context.historical_interactions, 1):
            preview = doc[:120].replace("\n", " ")
            logger.debug(f"  History[{i}]: {preview} ...")
    else:
        logger.info("No prior interactions found for this sender — first-time contact or cold DB")

    logger.info(f"Context fetch latency: {elapsed_ms:.0f} ms")

    # ── STEP 4: DRAFT ────────────────────────────────────────────────────────
    logger.info(_separator("STEP 4: DRAFT"))
    t0 = time.perf_counter()

    draft = DraftService.generate_reply(
        email_body=email.body,
        classification=classification,
        context=context,
    )
    workflow.draft = draft
    workflow.current_stage = "draft_generated"

    elapsed_ms = (time.perf_counter() - t0) * 1000
    logger.info(f"Tone              : {draft.tone}")
    logger.info(f"Confidence        : {draft.confidence_score:.2f}  |  Hallucination risk: {draft.hallucination_risk_score:.2f}")
    logger.info(f"Approval status   : {draft.approval_status}")
    logger.info(f"Personalized      : {draft.personalization_applied}")
    logger.info(f"LLM latency       : {elapsed_ms:.0f} ms")
    logger.debug(f"Draft reply: {draft.generated_reply}")

    # ── STEP 5: SCHEDULE ─────────────────────────────────────────────────────
    logger.info(_separator("STEP 5: SCHEDULE"))

    schedule = SchedulerService.schedule(
        priority=classification.priority_label,
        confidence_score=draft.confidence_score,
        spam_probability=classification.spam_probability,
        escalation_required=classification.escalation_required,
    )
    workflow.schedule = schedule
    workflow.current_stage = "scheduled"

    logger.info(f"Priority (normalized) : {schedule.priority}")
    logger.info(f"Queue status          : {schedule.queue_status}")
    logger.info(f"Scheduled at          : {schedule.scheduled_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    logger.info(f"Send time             : {schedule.send_time.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    logger.info(f"Requires approval     : {schedule.requires_human_approval}")
    if schedule.reviewer_notes:
        logger.warning(f"Reviewer notes        : {schedule.reviewer_notes}")

    # ── STEP 6: PERSIST ──────────────────────────────────────────────────────
    logger.info(_separator("STEP 6: PERSIST"))
    t0 = time.perf_counter()

    try:
        context_service.store_workflow(workflow)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.info(f"Workflow stored in ChromaDB  (sender={email.sender}, category={classification.category})")
        logger.info(f"Store latency: {elapsed_ms:.0f} ms")
    except Exception as e:
        logger.error(f"Failed to store workflow in ChromaDB: {e}", exc_info=True)

    # ── DONE ─────────────────────────────────────────────────────────────────
    total_ms = (time.perf_counter() - workflow_start) * 1000
    logger.info(_separator("DONE"))
    logger.info(f"Total workflow time: {total_ms:.0f} ms")

    return workflow


# ---------------------------------------------------------------------------
# Folder processor
# ---------------------------------------------------------------------------

def process_folder(folder_path: str):
    folder = Path(folder_path)

    if not folder.exists() or not folder.is_dir():
        logger.error(f"Invalid folder path: {folder_path}")
        return []

    files = [f for f in folder.iterdir() if f.is_file()]
    supported = [f for f in files if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    unsupported = [f for f in files if f.suffix.lower() not in SUPPORTED_EXTENSIONS]

    logger.info("=" * 60)
    logger.info(f"Processing folder : {folder_path}")
    logger.info(f"Total files found : {len(files)}  |  Supported: {len(supported)}  |  Skipped: {len(unsupported)}")
    if unsupported:
        logger.info(f"Skipped files     : {[f.name for f in unsupported]}")
    logger.info("=" * 60)

    processed = []
    failed = []

    for file in supported:
        logger.info(f"\n>>> Processing: {file.name}")
        try:
            result = run_workflow(str(file))
            processed.append(result)
            logger.info(f"<<< SUCCESS: {file.name}")

        except Exception as e:
            failed.append(file.name)
            logger.error(f"<<< FAILED: {file.name} — {e}", exc_info=True)

    # ── Session summary ───────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("SESSION SUMMARY")
    logger.info(f"  Processed : {len(processed)}")
    logger.info(f"  Failed    : {len(failed)}")
    logger.info(f"  Skipped   : {len(unsupported)}")
    if failed:
        logger.warning(f"  Failed files: {failed}")
    logger.info("=" * 60)

    return processed


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    results = process_folder(r"D:\Learning\AI\email_agent\FollowupEmails")

    if results:
        print(results[0].model_dump_json(indent=4))