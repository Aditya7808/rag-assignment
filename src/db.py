"""Pinecone vector store wrapper with metadata filtering."""

from pinecone import Pinecone, ServerlessSpec
from src.config import EMBEDDING_DIM, PINECONE_API_KEY, PINECONE_INDEX_NAME, TOP_K


def _get_index():
    """Return a connected Pinecone Index instance, creating it if missing."""
    if not PINECONE_API_KEY:
        raise RuntimeError("PINECONE_API_KEY is not set in environment / .env")
    pc = Pinecone(api_key=PINECONE_API_KEY)
    if not pc.has_index(PINECONE_INDEX_NAME):
        print(f"Creating Pinecone index '{PINECONE_INDEX_NAME}' (dim={EMBEDDING_DIM}, cosine)...")
        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=EMBEDDING_DIM,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return pc.Index(PINECONE_INDEX_NAME)


def upsert_records(records: list[dict]) -> None:
    """Upsert vector records with metadata into Pinecone."""
    index = _get_index()
    index.upsert(vectors=records)


def query_current_kb(query_embedding: list[float], top_k: int = TOP_K) -> list[dict]:
    """Query only status='current' KB articles, excluding deprecated docs like KB-002."""
    index = _get_index()
    res = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter={"status": {"$eq": "current"}},
    )
    matches = []
    for m in res.get("matches", []):
        meta = m.get("metadata", {})
        matches.append(
            {
                "doc_id": meta.get("doc_id", m.get("id", "")),
                "title": meta.get("title", ""),
                "score": float(m.get("score", 0.0)),
                "text": meta.get("text", ""),
            }
        )
    return matches
