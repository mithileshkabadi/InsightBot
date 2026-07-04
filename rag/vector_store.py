from core.config import Settings, get_settings
from rag.embeddings import get_embedding


class VectorStoreError(Exception):
    pass


def get_chroma_client(settings: Settings | None = None):
    active_settings = settings or get_settings()
    try:
        import chromadb
    except ImportError as exc:
        raise VectorStoreError("chromadb is not installed.") from exc

    try:
        return chromadb.HttpClient(
            host=active_settings.chroma_host,
            port=int(active_settings.chroma_port),
        )
    except Exception as exc:
        raise VectorStoreError(f"Could not connect to ChromaDB: {exc}") from exc


def get_or_create_collection(settings: Settings | None = None):
    active_settings = settings or get_settings()
    client = get_chroma_client(active_settings)
    try:
        return client.get_or_create_collection(active_settings.chroma_collection)
    except Exception as exc:
        raise VectorStoreError(f"Could not get ChromaDB collection: {exc}") from exc


def reset_collection(settings: Settings | None = None):
    active_settings = settings or get_settings()
    client = get_chroma_client(active_settings)
    try:
        client.delete_collection(active_settings.chroma_collection)
    except Exception:
        pass
    try:
        return client.get_or_create_collection(active_settings.chroma_collection)
    except Exception as exc:
        raise VectorStoreError(f"Could not reset ChromaDB collection: {exc}") from exc


def upsert_documents(chunks, settings: Settings | None = None):
    active_settings = settings or get_settings()
    if not chunks:
        return 0

    collection = get_or_create_collection(active_settings)
    ids = [chunk["id"] for chunk in chunks]
    documents = [chunk["text"] for chunk in chunks]
    metadatas = [chunk.get("metadata", {}) for chunk in chunks]
    embeddings = [get_embedding(text, active_settings) for text in documents]
    try:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
    except Exception as exc:
        raise VectorStoreError(f"Could not upsert ChromaDB documents: {exc}") from exc
    return len(chunks)


def query_collection(query_text, top_k=5, settings: Settings | None = None):
    active_settings = settings or get_settings()
    collection = get_or_create_collection(active_settings)
    embedding = get_embedding(query_text, active_settings)
    try:
        results = collection.query(query_embeddings=[embedding], n_results=top_k)
    except Exception as exc:
        raise VectorStoreError(f"Could not query ChromaDB collection: {exc}") from exc

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    ids = results.get("ids", [[]])[0]
    return [
        {"id": item_id, "text": text, "metadata": metadata or {}}
        for item_id, text, metadata in zip(ids, documents, metadatas, strict=False)
    ]


def collection_count(settings: Settings | None = None):
    collection = get_or_create_collection(settings)
    try:
        return collection.count()
    except Exception as exc:
        raise VectorStoreError(f"Could not count ChromaDB documents: {exc}") from exc
