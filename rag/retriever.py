from core.config import Settings, get_settings
from rag.vector_store import query_collection


def retrieve_relevant_context(
    question: str,
    top_k: int = 5,
    settings: Settings | None = None,
):
    active_settings = settings or get_settings()
    return query_collection(question, top_k=top_k, settings=active_settings)
