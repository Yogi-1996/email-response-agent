from models.draft import DraftObject


class ValidationService:

    @staticmethod
    def validate_draft(draft: DraftObject) -> bool:

        blocked_words = ["guaranteed", "legal advice"]

        for word in blocked_words:
            if word in draft.generated_reply.lower():
                return False

        return True