"""ChromaDB similarity search and document retrieval."""

import chromadb

from .config import Config
from .llm import embed


def retrieve(
    query: str,
    config: Config,
) -> tuple[list[str], list[dict]]:
    """Retrieve relevant documents from ChromaDB.

    Args:
        query: Query text
        config: Config object

    Returns:
        Tuple of (chunk_texts, metadatas)
    """
    # Embed query
    query_embedding = embed(
        query,
        config.embed_model,
        config.ollama_base_url,
    )

    # Connect to ChromaDB and search
    db = chromadb.PersistentClient(path=str(config.chroma_path()))

    try:
        collection = db.get_collection(name=config.collection)
    except (ValueError, Exception):
        # Collection doesn't exist or other error
        return [], []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=config.top_k,
    )

    if not results or not results.get("documents"):
        return [], []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0] if results.get("metadatas") else []

    return documents, metadatas


def ensure_collection_exists(config: Config) -> None:
    """Ensure the configured collection exists, creating it if needed.

    Args:
        config: Config object
    """
    try:
        db = chromadb.PersistentClient(path=str(config.chroma_path()))

        # Check if collection exists, if not create it
        collections = {col.name for col in db.list_collections()}
        if config.collection not in collections:
            db.create_collection(name=config.collection)
    except Exception:
        # Silently ignore any errors - collection creation is optional
        pass


def list_collections(config: Config) -> list[dict]:
    """List all collections and document counts.

    Returns:
        List of dicts with collection name and doc count
    """
    db = chromadb.PersistentClient(path=str(config.chroma_path()))

    try:
        collections = db.list_collections()
    except Exception:
        return []

    result = []
    for col in collections:
        try:
            full_col = db.get_collection(name=col.name)
            count = full_col.count()
            result.append({
                "name": col.name,
                "count": count,
            })
        except Exception:
            continue

    return result
