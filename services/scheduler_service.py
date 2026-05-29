from models.schedule import ScheduleObject
from datetime import datetime, timedelta


class SchedulerService:

    @staticmethod
    def schedule(priority: str) -> ScheduleObject:

        if priority == "critical":
            send_time = datetime.utcnow() + timedelta(minutes=5)

        elif priority == "high":
            send_time = datetime.utcnow() + timedelta(minutes=30)

        else:
            send_time = datetime.utcnow() + timedelta(hours=4)

        return ScheduleObject(
            send_time=send_time,
            priority=priority,
            queue_status="waiting_approval"
        )