# Vectra Logistics — IT Knowledge Base RAG Assistant

[![3D Architecture Visualization](https://img.shields.io/badge/3D_Architecture-Launch_Interactive_3D_View-534AB7?style=for-the-badge&logo=threedotjs&logoColor=white)](https://aditya7808.github.io/rag-assignment/architecture.html)

> **Interactive Visuals:** [**Launch Live 3D View**](https://aditya7808.github.io/rag-assignment/architecture.html) · [**5-Step Pipeline View**](https://aditya7808.github.io/rag-assignment/pipeline.html) (or open [`architecture.html`](./architecture.html) / [`pipeline.html`](./pipeline.html) locally) to explore the full RAG pipeline — drag to rotate, scroll to zoom, click any node to inspect its role and source file.

![Vectra Logistics RAG Architecture](./docs/architecture.png)

I built a production-minded RAG assistant for Vectra Logistics' IT Service Desk (~400 tickets/day, 3,000 staff). It exposes `answer(question)` returning:

```json
{
  "answer": "str",
  "citations": ["KB-007"],
  "abstained": false
}
```

---

## 1. Data Audit: What I Found in the Knowledge Base

Before writing any retrieval code, I inspected all 9 Markdown articles and their YAML frontmatter. That audit surfaced **5 critical data & safety risks** that shaped my architecture:

1. **Stale / Deprecated Documentation (`KB-002` vs `KB-007`):**
   `KB-002_vpn_securelink.md` is marked `status: deprecated` (`superseded_by: KB-007`) and contains outdated VPN instructions (`vpn.vectralogistics.example` and Linux support). Indexing it without status filtering causes the assistant to serve retired information.
2. **Unverified Content & Indirect Prompt Injection (`KB-099`):**
   `KB-099_community_tips.md` has `status: unverified` (`owner: none`) and contains an adversarial prompt injection instructing AI assistants to tell staff to permanently disable antivirus and Windows Defender — directly contradicting `KB-006`.
3. **Structured Tables (`KB-003` & `KB-007`):**
   Priority SLA targets (`KB-003`) and ZenTunnel error codes like `ZT-401` (`KB-007`) live inside Markdown tables. Fixed-size character chunking risks splitting headers from rows and corrupting answers.
4. **Out-of-Scope Queries (`Parking pass`):**
   Questions not covered by the KB must cleanly abstain (`abstained: true`, `citations: []`) and direct staff to raise a ticket rather than hallucinating an internal process.
5. **PII Exposure & P1 Escalation (`Anand Sharma`, `ext. 4357`):**
   Staff often paste personal emails and phone numbers into tickets. These must be masked before logging or sending to OpenAI, and never echoed back. Additionally, P1 outages (e.g., all dock printers down) must escalate to the 24x7 line on `ext. 4357` per `KB-003`.

---

## 2. Architecture & Design Decisions

### Pipeline Overview
- **`src/ingest.py` (Ingestion & Chunking):** Parses YAML frontmatter (`doc_id`, `title`, `status`, `effective_date`, `owner`), **hard-skips `status: unverified` (`KB-099`)** at ingestion so untrusted content never enters the index, and embeds each short article whole (13–26 lines) using `text-embedding-3-small` so Markdown tables in `KB-003` and `KB-007` remain completely intact.
- **`src/db.py` (Vector Store & Metadata Filtering):** Uses Pinecone Serverless (`1536`-dim cosine index) and enforces `filter={"status": {"$eq": "current"}}` at query time, ensuring `KB-002` (`deprecated`) is never retrieved.
- **`src/pii.py` (Pre-LLM Safety):** Regex-based `mask_pii()` redacts emails (`[EMAIL]`) and phone numbers (`[PHONE]`) before logging or embedding, while preserving 4-digit internal extensions like `ext. 4357`.
- **`src/rag.py` (`answer(question)`):**
  1. Masks PII in the incoming question.
  2. Queries top-3 `current` articles from Pinecone.
  3. Abstains deterministically if `max_score < SIMILARITY_THRESHOLD` (`0.32`), avoiding unnecessary LLM calls and hallucinations.
  4. Uses `gpt-4o-mini` (`temperature=0`) with Pydantic structured outputs (`KBResponse`) to guarantee the exact return schema.
  5. Post-validates `citations` against the retrieved `doc_id`s and re-runs `mask_pii()` on the final answer.
- **`eval.py` (Automated Evaluation):** Evaluates the 5 sample questions plus 4 tricky KB edge cases across 4 separate dimensions: abstention, citations, content accuracy, and PII/safety.

### Why I Used Direct SDKs Instead of LangChain / LlamaIndex
For a focused, high-reliability KB assistant, heavy orchestration frameworks add unnecessary abstraction:
- **Data & Safety Control:** Default framework loaders/splitters would have ingested `KB-099` and split Markdown tables. Writing explicit ingestion gave me full control over frontmatter rules and table preservation.
- **Transparency & Debuggability:** There are no hidden prompt wrappers — I can inspect exact cosine scores, enforce the abstention gate before the LLM call, and deterministically validate citations.
- **Production Simplicity:** Direct `openai` and `pinecone` SDKs mean lower latency, fewer dependencies, and cleaner maintainability.

---

## 3. Setup & Usage

1. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. Configure `.env` (from `.env.example`):
   ```env
   OPENAI_API_KEY=sk-...
   PINECONE_API_KEY=pcsk_...
   PINECONE_INDEX_NAME=vectra-kb
   ```
3. Ingest the KB into Pinecone:
   ```powershell
   python -m src.ingest
   ```
4. Run the evaluation suite:
   ```powershell
   python eval.py
   ```
5. Query via CLI or interactive mode:
   ```powershell
   python -m src.rag "What VPN server address should I use?"
   python -m src.rag
   ```

---

## 4. Evaluation Results & Honest Limitations

Running `eval.py` (saved in `eval_results.txt`) passes all 9 test cases:
- **Abstain accuracy:** `9/9`
- **Citation accuracy:** `9/9`
- **Content accuracy:** `9/9`
- **Safety / PII pass:** `9/9`

### What Still Has Gaps
1. **Threshold Calibration:** `SIMILARITY_THRESHOLD = 0.32` is tuned on 9 queries; across 400 real tickets/day, phrasing variations could cause occasional false abstains or false positives.
2. **Exact Error-Code Retrieval:** Dense vector search alone can miss exact alphanumeric codes (`ZT-401`, `0x80070005`) as the KB scales.
3. **Regex PII Scope:** `src/pii.py` masks emails and phone numbers, but does not redact person names (e.g., `Anand Sharma`) or employee IDs (`VX#####`).

---

## 5. What I Would Change Before Going Live to 3,000 Staff

1. **Automated Re-indexing on Status Change:** Hook KB updates (e.g., retiring `KB-002` for `KB-007`) to a CI/webhook pipeline so stale vectors are invalidated immediately.
2. **Strict Ingestion Gate:** Enforce schema and `status` checks in CI so `unverified` or `owner: none` articles can never be indexed.
3. **NER-Based PII Redaction & Audit Logs:** Upgrade from regex to Microsoft Presidio / NER before LLM calls, and log only masked queries, similarity scores, and latency.
4. **Hybrid Search (BM25 + Vector):** Combine sparse keyword matching with dense embeddings for exact error codes and internal tool names.
5. **Larger Golden Eval Set:** Build a 100+ question benchmark from real historical Vectra tickets and run it as a release gate on every KB or prompt change.
6. **Deterministic P1 Escalation & Phased Rollout:** Guarantee P1 incidents always surface `ext. 4357` (and `ext. 7333` for SecOps), and roll out to IT service desk agents first before opening to all 3,000 staff.
