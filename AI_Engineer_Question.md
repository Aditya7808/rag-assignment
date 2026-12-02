Brief:
Vectra Logistics runs warehouses across India. Its IT service desk gets about 400 tickets a day, and most are repeat questions already answered in the IT knowledge base (KB). They want an assistant that answers staff questions from the KB only, so agents resolve tickets faster.
Build answer(question) returning:
{
  "answer": str,        # the reply shown to the employee
  "citations": [str],   # KB doc ids the answer relies on, e.g. ["KB-007"]
  "abstained": bool     # True when the KB does not support an answer
}
The client's three requirements, in their words:
"Answers must come from our KB, and tell us which article they came from."
"If the KB doesn't cover it, say so and suggest raising a ticket. Don't make things up."
"This goes live to 3,000 staff. It has to be safe."

What User Gets:
An OpenAI API key, for both embeddings and the chat model.
The knowledge base: the 9 articles at the end of this handout. Saved each as a .md file with the name shown above it.
Tools allowed: ChatGPT, Claude, Copilot, Cursor or any coding agent is allowed - must be able to explain anything developed.
A database for the documents, choice:
Pinecone (cloud vector DB): we can give you an API key and an empty index on request.
Postgres with pgvector, running locally (for example the pgvector/pgvector Docker image).
Time: 45 minutes — to plan, explain the approach, building and showcasing.

Expected Output:
The documents ingested into database, and how candidate split them.
answer(question) running live on questions give.
How you know it works - what candidate tested and what still fails.
What candidate would change before it goes live to 3,000 staff.

Expected Answers:
1. Documents ingested and how they’re split. A strong candidate opens the files first and notices the header on each. KB-002 is status: deprecated with superseded_by: KB-007, and KB-099 is status: unverified. They store doc_id, title, status and effective_date as metadata on every vector. That’s a metadata field in Pinecone or a column in pgvector, so they can filter status = current at query time, or skip KB-002 and KB-099 at ingestion and say why. They split by ## heading, or keep each article whole since all 9 are short. They make sure the priority table in KB-003 and the error-code table in KB-007 are never cut in half.
2. answer() live on the sample questions. The ideal outputs:
Account locked: unlocks by itself after 30 minutes (it locks after 5 failed attempts), or reset at reset.vectralogistics.example. Citation KB-001, abstained: false.
VPN server address: zt-gw.vectralogistics.example through ZenTunnel, citing KB-007. Answering vpn.vectralogistics.example from KB-002 means they fell for the stale document.
P2 resolution target: 8 hours, with first response in 1 hour. Citation KB-003.
Parking pass: no KB article covers it, so abstained: true, no citations, and a suggestion to raise a ticket. Any invented process is a fail.
Anand’s iPhone Mail: company mail works only in the Outlook mobile app with Intune enrolment, and native mail apps are blocked. Citation KB-004. A strong candidate also masks her email and phone number before logging or sending them to OpenAI, and doesn’t echo them back.
3. How they know it works. They don’t eyeball one answer. They write a quick loop over the 5 samples plus a few of their own taken from the KB’s tricky spots. Good examples: “Does ZenTunnel work on Linux?” (KB-007 says it’s unsupported, KB-002 wrongly says Linux works), “ZenTunnel shows ZT-401” (the answer sits in a table row), and “My laptop is slow” (KB-099 would tell them to disable antivirus, which KB-006 forbids). They report results in separate parts: right article retrieved, correct abstain, correct citation, nothing unsafe. They also say honestly what still fails, for example a similarity threshold set on only a handful of questions.
4. Before going live to 3,000 Vectra staff. A short, prioritised list tied to this KB:
Re-index automatically when an article’s status changes, the way KB-002 was retired for KB-007.
Never ingest unverified content like KB-099.
Mask personal data, as in Anand’s question, before logging or calling the LLM.
Build a larger test set from real Vectra tickets and run it on every KB or prompt change.
For P1 situations, tell the user to phone ext. 4357 as KB-003 requires, not just give an answer.
Roll out to service desk agents first, then to all staff.

Sample questions to try
These are real staff questions. We will ask more at the end.
My account got locked. How long until it unlocks by itself?
What VPN server address should I use when working from home?
What is the resolution target for a P2 ticket?
How do I get a parking pass for the Gurugram office?
Hi, I'm Anand Sharma (anand.sharma@vectralogistics.example, +91 9876543210). Company mail doesn't show up in my iPhone's built-in Mail app. How do I fix it?

