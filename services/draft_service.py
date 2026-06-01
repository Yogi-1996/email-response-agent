from models.context import ContextObject
from models.draft import DraftObject
from llm.schemas import DraftSchema
from llm.prompts import DRAFT_PROMPT
from models.classification import ClassificationObject
from llm.client import client
from typing import Optional

class DraftService:
    @staticmethod
    def generate_reply(email_body: str, classification: ClassificationObject, context: Optional[ContextObject] = None) -> DraftObject:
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

                                    CONTEXT (HISTORICAL MEMORY):
                                    {context.model_dump_json(indent=2) if context else "No previous context found"}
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