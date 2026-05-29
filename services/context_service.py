from models.context import (
    ContextObject,
    CustomerMetadata,
    PreviousReply
)


class ContextService:

    @staticmethod
    def fetch_context(customer_email: str) -> ContextObject:

        return ContextObject(
            historical_interactions=[
                "Customer reported login issue last month",
                "Requested refund previously"
            ],
            customer_metadata=CustomerMetadata(
                customer_id="CUST-1001",
                customer_name="John Doe",
                tier="gold",
                region="US"
            ),
            previous_replies=[
                PreviousReply(
                    timestamp="2026-05-20",
                    reply_body="We are investigating your issue."
                )
            ],
            sentiment_history=["neutral", "negative"]
        )