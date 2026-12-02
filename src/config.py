"""Configuration constants for the Vectra Logistics KB RAG assistant."""

import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "vectra-kb")

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536
CHAT_MODEL = "gpt-4o-mini"

TOP_K = 3
# Cosine similarity below this threshold triggers abstention before calling the LLM.
SIMILARITY_THRESHOLD = 0.32

KB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "kb")
