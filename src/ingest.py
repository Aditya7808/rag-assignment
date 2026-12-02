"""Ingest Vectra Logistics KB markdown articles into Pinecone."""

import glob
import os
import yaml
from openai import OpenAI

from src.config import EMBEDDING_MODEL, KB_DIR, OPENAI_API_KEY
from src.db import upsert_records


def parse_markdown_with_frontmatter(filepath: str) -> tuple[dict, str]:
    """Split a markdown file into its YAML frontmatter metadata and body text."""
    with open(filepath, "r", encoding="utf-8") as f:
        raw = f.read()

    if not raw.startswith("---"):
        raise ValueError(f"Missing YAML frontmatter in {filepath}")

    parts = raw.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"Malformed YAML frontmatter in {filepath}")

    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].strip()
    return meta, body


def load_kb_documents(kb_dir: str = KB_DIR) -> list[dict]:
    """Load KB articles, blocking unverified content at ingestion time."""
    docs = []
    for filepath in sorted(glob.glob(os.path.join(kb_dir, "*.md"))):
        meta, body = parse_markdown_with_frontmatter(filepath)
        doc_id = str(meta.get("doc_id", ""))
        status = str(meta.get("status", "unknown")).lower()

        # Never ingest unverified content (e.g., KB-099 with unsafe community tips / prompt injection).
        if status == "unverified":
            print(f"[SKIP] {doc_id} ({os.path.basename(filepath)}): status=unverified")
            continue

        # Each KB article is short (13-26 lines), so keeping it whole preserves Markdown tables
        # (such as the SLA table in KB-003 and the error-code table in KB-007) without splitting rows.
        docs.append(
            {
                "id": doc_id,
                "text": body,
                "metadata": {
                    "doc_id": doc_id,
                    "title": str(meta.get("title", "")),
                    "status": status,
                    "effective_date": str(meta.get("effective_date", "")),
                    "owner": str(meta.get("owner", "")),
                    "text": body,
                },
            }
        )
        print(f"[LOAD] {doc_id}: status={status} ({len(body)} chars)")
    return docs


def ingest_kb() -> int:
    """Embed and upsert valid KB documents into Pinecone."""
    docs = load_kb_documents()
    if not docs:
        print("No documents to ingest.")
        return 0

    client = OpenAI(api_key=OPENAI_API_KEY)
    embeddings_resp = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=[d["text"] for d in docs],
    )

    records = [
        {
            "id": doc["id"],
            "values": emb.embedding,
            "metadata": doc["metadata"],
        }
        for doc, emb in zip(docs, embeddings_resp.data)
    ]

    upsert_records(records)
    print(f"Successfully upserted {len(records)} KB documents to Pinecone.")
    return len(records)


if __name__ == "__main__":
    ingest_kb()
