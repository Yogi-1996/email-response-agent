from datetime import datetime, timedelta
from models.schedule import ScheduleObject


class SchedulerService:

    # Emails with confidence below this threshold get blocked regardless of priority
    CONFIDENCE_BLOCK_THRESHOLD = 0.5

    # Emails with spam probability above this get blocked
    SPAM_BLOCK_THRESHOLD = 0.6

    @staticmethod
    def schedule(
        priority: str,
        confidence_score: float = 1.0,
        spam_probability: float = 0.0,
        escalation_required: bool = False,
    ) -> ScheduleObject:

        now = datetime.utcnow()
        priority_normalized = priority.strip().lower()

        # ── Block low-confidence or likely-spam drafts ───────────────────────
        if (
            spam_probability >= SchedulerService.SPAM_BLOCK_THRESHOLD
            or confidence_score < SchedulerService.CONFIDENCE_BLOCK_THRESHOLD
        ):
            return ScheduleObject(
                scheduled_at=now,
                send_time=now,
                priority=priority_normalized,
                queue_status="blocked",
                requires_human_approval=True,
                reviewer_notes=(
                    f"Blocked: spam_probability={spam_probability:.2f}, "
                    f"confidence_score={confidence_score:.2f}"
                ),
            )

        # ── Determine send_time and approval based on priority ───────────────
        if priority_normalized == "critical":
            send_time = now + timedelta(minutes=5)
            # Critical + escalation: auto-queue so it goes fast;
            # human can still intervene before send_time
            requires_human_approval = False
            queue_status = "queued"

        elif priority_normalized == "high":
            send_time = now + timedelta(minutes=30)
            # High priority needs a human glance but should go soon
            requires_human_approval = True
            queue_status = "waiting_approval"

        elif priority_normalized == "medium":
            send_time = now + timedelta(hours=2)
            requires_human_approval = True
            queue_status = "waiting_approval"

        else:
            # low / unknown
            send_time = now + timedelta(hours=4)
            requires_human_approval = True
            queue_status = "waiting_approval"

        # Escalation flag always forces human approval, even on critical
        if escalation_required:
            requires_human_approval = True
            queue_status = "waiting_approval"

        return ScheduleObject(
            scheduled_at=now,
            send_time=send_time,
            priority=priority_normalized,
            queue_status=queue_status,
            requires_human_approval=requires_human_approval,
        )