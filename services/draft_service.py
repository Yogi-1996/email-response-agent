from models.draft import DraftObject
from services.llm.schemas import DraftSchema
from services.llm.prompts import DRAFT_PROMPT
from models.classification import ClassificationObject
from services.llm.client import client

class DraftService:
    @staticmethod
    def generate_reply(email_body: str, classification: ClassificationObject) -> DraftObject:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_model=DraftSchema,
            temperature=0.4,
            messages=[
                {
                    "role": "system",
                    "content": DRAFT_PROMPT
                },
                {
                    "role": "user",
                    "content": f"""
                                    CUSTOMER EMAIL:
                                    {email_body}

                                    CLASSIFICATION:
                                    {classification.model_dump_json(indent=2)}
                                """
                }
            ]
        )
        return DraftObject(
            subject=response.subject,
            generated_reply=response.reply,
            confidence_score=(response.confidence_score),
            tone=response.tone,
            approval_status="pending",
            generated_by=("llama-3.3-70b-versatile"),
            personalization_applied=False,
            hallucination_risk_score=0.1
        )