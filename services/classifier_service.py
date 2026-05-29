from models.classification import ClassificationObject
from services.llm.client import client
from services.llm.schemas import ClassificationSchema
from services.llm.prompts import CLASSIFIER_PROMPT 
from services.llm.exceptions import LLMServiceError


class ClassifierService:

    @staticmethod
    def classify(email_body: str):
        try:

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                response_model=ClassificationSchema,
                temperature=0.1,
                messages=[
                    {
                        "role": "system",
                        "content": CLASSIFIER_PROMPT
                    },

                    {
                        "role": "user",
                        "content": f"""
                                    Classify this customer email:
                                    EMAIL:
                                    {email_body}
                                    """
                    }
                ]
            )

            return ClassificationObject(
                sentiment=response.sentiment,
                urgency=response.urgency,
                intent=response.intent,
                category=response.category,
                spam_probability=response.spam_probability,
                language=response.language,
                priority_label=response.priority_label,
                confidence_score=response.confidence_score,
                escalation_required=response.escalation_required,
                notes=response.reasoning
            )
        
        except Exception as e:
            raise LLMServiceError(f"Classifier failed: {str(e)}")