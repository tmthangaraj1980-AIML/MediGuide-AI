"""LangGraph orchestration: retrieve -> check -> answer (or abstain).

The graph never searches beyond the currently selected article.
A similarity score is only a relevance signal, not proof of answer sufficiency.
"""
from __future__ import annotations
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .rag_service import retrieve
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


def retrieve_node(state: ChatState) -> dict:
    return {"passages": retrieve(state["question"], state["article"]["id"], k=5)}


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
