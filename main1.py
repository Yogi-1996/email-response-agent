from services.parser_service import (
    EmailParserService
)

from services.classifier_service import (
    ClassifierService
)

from services.draft_service import (
    DraftService
)


def run_workflow():

    print("\n========== EMAIL AGENT ==========\n")

    # STEP 1 — Parse Email
    print("STEP 1 — Parsing email...\n")

    email = EmailParserService.parse_eml(
        "sample.eml"
    )

    print("EMAIL PARSED SUCCESSFULLY\n")

    print("EMAIL OBJECT:\n")

    print(
        email.model_dump_json(
            indent=4
        )
    )

    # STEP 2 — AI Classification
    print("\nSTEP 2 — Running AI classifier...\n")

    classification = (
        ClassifierService.classify(
            email.body
        )
    )

    print("CLASSIFICATION COMPLETE\n")

    print(
        classification.model_dump_json(
            indent=4
        )
    )

    # STEP 3 — Draft Generation
    print("\nSTEP 3 — Generating AI draft reply...\n")

    draft = DraftService.generate_reply(

        email.body,

        classification
    )

    print("DRAFT GENERATED\n")

    print(
        draft.model_dump_json(
            indent=4
        )
    )

    print("\n========== WORKFLOW COMPLETE ==========\n")


if __name__ == "__main__":

    run_workflow()
