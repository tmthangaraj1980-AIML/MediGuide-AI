"""LangGraph orchestration: retrieve -> check -> answer (or abstain).

The graph never searches beyond the currently selected article.
A similarity score is only a relevance signal, not proof of answer sufficiency.
"""
from __future__ import annotations
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from functools import lru_cache
from .rag_service import model, retrieve
from .llm_service import answer_with_fallback

class ChatState(TypedDict, total=False):
    question: str
    article: dict
    passages: list[dict]
    answer: str
    provider: str | None
    elapsed_ms: int | None
    matched: bool
    source_section_id: str | None


# Overview questions ("what is this article about?") share few words with any
# passage, so they score below the relevance gate. When a question is close to
# one of these examples, the article title is added to the search query.
OVERVIEW_EXAMPLES = [
    "What is this article about?",
    "What does this article say?",
    "Summarize this article.",
    "Give me a summary.",
    "What are the main points of this article?",
    "What are the key points?",
    "Give me an overview.",
    "Explain this topic in simple words.",
]
OVERVIEW_THRESHOLD = 0.55


@lru_cache(maxsize=1)
def _overview_vectors():
    return model().encode(OVERVIEW_EXAMPLES, normalize_embeddings=True)


def is_overview_question(question: str) -> bool:
    vector = model().encode([question], normalize_embeddings=True)
    return float((vector @ _overview_vectors().T).max()) >= OVERVIEW_THRESHOLD


def retrieve_node(state: ChatState) -> dict:
    question = state["question"]
    article = state["article"]
    query = f"{article['title']}: {question}" if is_overview_question(question) else question
    return {"passages": retrieve(query, article["id"], k=5)}


def check_node(state: ChatState) -> dict:
    passages = state.get("passages", [])
    # This only gates clearly irrelevant or empty retrieval. The LLM must
    # still determine whether the passages truly answer the question.
    relevant = bool(passages and passages[0]["score"] >= 0.20)
    return {"matched": relevant}


def route(state: ChatState) -> str:
    return "generate" if state["matched"] else "abstain"


def generate_node(state: ChatState) -> dict:
    answer, provider, elapsed_ms = answer_with_fallback(
        state["question"], state["article"], state["passages"]
    )
    return {"answer": answer, "provider": provider, "elapsed_ms": elapsed_ms,
            "source_section_id": state["passages"][0]["section_id"]}


def abstain_node(state: ChatState) -> dict:
    return {"answer": "I couldn't find relevant information in this article.",
            "provider": None, "elapsed_ms": None, "matched": False,
            "source_section_id": None}


def create_graph():
    graph = StateGraph(ChatState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("check", check_node)
    graph.add_node("generate", generate_node)
    graph.add_node("abstain", abstain_node)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "check")
    graph.add_conditional_edges("check", route, {"generate": "generate", "abstain": "abstain"})
    graph.add_edge("generate", END)
    graph.add_edge("abstain", END)
    return graph.compile()

chat_graph = create_graph()
