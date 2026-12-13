import chromadb

from app.config import settings


def get_collection():
    """Open (or create) the Chroma collection stored on disk."""
    client = chromadb.PersistentClient(path=settings.chroma_path)
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def search(query: str, k: int = 3) -> list[dict]:
    """Return the k chunks most similar in meaning to the query."""
    collection = get_collection()
    result = collection.query(query_texts=[query], n_results=k)

    hits = []
    for text, meta, distance in zip(
        result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        hits.append(
            {
                "text": text,
                "source": meta["source"],
                "section": meta["section"],
                "distance": round(distance, 3),
            }
        )
    return hits