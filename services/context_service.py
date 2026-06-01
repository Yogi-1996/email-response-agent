from datetime import datetime
import chromadb
from uuid import uuid4
from sentence_transformers import SentenceTransformer
from models.context import ContextObject, CustomerMetadata, PreviousReply


class ContextService:

    def __init__(self):
        self.client = chromadb.PersistentClient(path="./chroma_db")
        self.collection = self.client.get_or_create_collection(name="customer_support_memory")
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    def build_memory_document(self, workflow) -> str:

        return f"""
            Customer Issue:
            {workflow.classification.category}

            Problem:
            {workflow.email.body}

            Impact:
            {workflow.classification.priority_label}

            Resolution:
            {workflow.draft.generated_reply}
            """.strip()

    def store_workflow(self, workflow):

        document = self.build_memory_document(workflow)

        embedding = self.embedding_model.encode(document).tolist()
            
        metadata = {
            "customer_id": workflow.email.sender,
            "sender": workflow.email.sender,
            "category": workflow.classification.category,
            "priority": workflow.classification.priority_label,
            "sentiment": workflow.classification.sentiment,
            "thread_id": workflow.email.thread_id
        }

        self.collection.add(
            ids=[str(uuid4())],
            documents=[document],
            embeddings=[embedding],
            metadatas=[metadata]
        )

    def search_similar_emails(
        self,
        query: str,
        sender: str,
        category: str,
        top_k: int = 3
    ):
        embedding = self.embedding_model.encode(query).tolist()

        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where={
                "sender": sender,
                #"category": category
            }
        )

        return results

    def build_context(self, query: str, sender: str, category: str):
        results = self.search_similar_emails(
            query=query,
            sender=sender,
            category=category
        )

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        historical_interactions = []
        previous_replies = []
        sentiment_history = []
        unresolved_issues = []

        for doc, meta in zip(docs, metas):

            historical_interactions.append(doc)

            if meta:
                sentiment_history.append(meta.get("sentiment", "neutral"))

                if meta.get("priority") in ["High", "Critical"]:
                    unresolved_issues.append(doc)

                previous_replies.append(
                    PreviousReply(
                        timestamp=datetime.utcnow(),
                        reply_body=doc
                    )
                )

        return ContextObject(
            historical_interactions=historical_interactions,
            customer_metadata=CustomerMetadata(
                customer_id=sender,
                customer_name="unknown",
                email=sender,
                tier="unknown",
                region="unknown"
            ),
            previous_replies=previous_replies,
            sentiment_history=sentiment_history,
            unresolved_issues=unresolved_issues,
            internal_notes=[]
        )