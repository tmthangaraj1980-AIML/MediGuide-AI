# Architecture

Browser → FastAPI `/api/chat` → LangGraph (`retrieve` → `check` → `generate` or `abstain`) → article-scoped FAISS → Groq (primary, alternate model) → optional Gemini.

All content citations point to the selected article and its source URL. Retrieval relevance alone is not proof of factual correctness. The LLM is explicitly instructed not to add external knowledge.
