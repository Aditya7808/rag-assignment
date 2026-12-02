"""Core RAG pipeline exposing answer(question) -> {answer, citations, abstained}."""

from openai import OpenAI
from pydantic import BaseModel

from src.config import (
    CHAT_MODEL,
    EMBEDDING_MODEL,
    OPENAI_API_KEY,
    SIMILARITY_THRESHOLD,
    TOP_K,
)
from src.db import query_current_kb
from src.pii import mask_pii

ABSTAIN_REPLY = (
    "I couldn't find an answer to that in the Vectra IT knowledge base. "
    "Please raise a ticket with the IT Service Desk so an agent can help you."
)

SYSTEM_PROMPT = """You are the Vectra Logistics IT Service Desk assistant.
Answer staff questions ONLY using the provided Knowledge Base (KB) articles.

Rules:
1. Ground every claim strictly in the provided KB context. Do NOT invent steps, URLs, numbers, or policies.
2. If the provided KB articles do not clearly answer the question, set abstained=true, citations=[], and suggest raising an IT Service Desk ticket.
3. Cite only the exact KB doc_id(s) (e.g. "KB-007") you relied on.
4. Never echo back personal data (emails, phone numbers, names) or placeholders like [EMAIL]/[PHONE].
5. If the user describes a P1 situation (site/warehouse/dispatch stopped, all dock printers down, active security/ransomware incident), remind them to also phone the 24x7 desk line on ext. 4357 (or SecOps ext. 7333 for security incidents) as required by the KB.
"""


class KBResponse(BaseModel):
    answer: str
    citations: list[str]
    abstained: bool


def answer(question: str) -> dict:
    """Answer a staff IT question from current KB articles only."""
    # Mask PII before logging or sending anything to OpenAI.
    safe_question = mask_pii(question)

    client = OpenAI(api_key=OPENAI_API_KEY)
    emb_resp = client.embeddings.create(model=EMBEDDING_MODEL, input=safe_question)
    query_vec = emb_resp.data[0].embedding

    matches = query_current_kb(query_vec, top_k=TOP_K)
    if not matches or matches[0]["score"] < SIMILARITY_THRESHOLD:
        return {
            "answer": ABSTAIN_REPLY,
            "citations": [],
            "abstained": True,
        }

    retrieved_ids = {m["doc_id"] for m in matches}
    context_blocks = [
        f"--- {m['doc_id']} ({m['title']}) [score={m['score']:.3f}] ---\n{m['text']}"
        for m in matches
    ]
    context_str = "\n\n".join(context_blocks)

    completion = client.beta.chat.completions.parse(
        model=CHAT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context_str}\n\nQuestion:\n{safe_question}",
            },
        ],
        response_format=KBResponse,
    )

    parsed: KBResponse = completion.choices[0].message.parsed
    if parsed.abstained:
        return {
            "answer": parsed.answer or ABSTAIN_REPLY,
            "citations": [],
            "abstained": True,
        }

    # Only allow citations that were actually retrieved.
    valid_citations = [c for c in parsed.citations if c in retrieved_ids]
    safe_answer = mask_pii(parsed.answer)

    return {
        "answer": safe_answer,
        "citations": valid_citations,
        "abstained": False,
    }


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) > 1:
        q = " ".join(sys.argv[1:])
        print(json.dumps(answer(q), indent=2))
    else:
        print("Vectra IT KB Assistant (type 'exit' to quit)")
        while True:
            q = input("\nQuestion: ").strip()
            if not q or q.lower() in {"exit", "quit"}:
                break
            print(json.dumps(answer(q), indent=2))
