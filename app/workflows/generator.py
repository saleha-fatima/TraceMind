import re
from functools import lru_cache

from app.llm.client import get_llm
from app.prompts.generation import GENERATION_PROMPT
from app.retrieval.context import format_context
from app.schemas.answer import GeneratedAnswer
from app.workflows.state import TraceMindState

INLINE_CITATION_PATTERN = re.compile(r"\[([A-Za-z0-9_-]+_\d+)\]")


@lru_cache(maxsize=1)
def get_generation_chain():
    structured_llm = get_llm().with_structured_output(GeneratedAnswer)
    return GENERATION_PROMPT | structured_llm


def resolve_cited_chunk_ids(generated, chunk_lookup):
    inline_ids = list(dict.fromkeys(INLINE_CITATION_PATTERN.findall(generated.answer)))
    if any(chunk_id not in chunk_lookup for chunk_id in inline_ids):
        return generated.answer, []
    if inline_ids:
        return generated.answer, inline_ids
    structured_ids = [
        chunk_id for chunk_id in dict.fromkeys(generated.cited_chunk_ids)
        if chunk_id in chunk_lookup
    ]
    if not structured_ids:
        return generated.answer, []
    sources = " ".join(f"[{chunk_id}]" for chunk_id in structured_ids)
    return f"{generated.answer.rstrip()}\n\nSources: {sources}", structured_ids


def generate_answer(state: TraceMindState):
    status = state.get("evidence_status", "insufficient")
    relevant_ids = set(state.get("relevant_chunk_ids", []))
    supporting_chunks = [chunk for chunk in state.get("retrieved_chunks", []) if chunk["chunk_id"] in relevant_ids]
    # Abstain if no useful evidence exists
    if status == "insufficient" or not supporting_chunks:
        missing = state.get("missing_information", [])
        answer = ("I couldn't find sufficient evidence "
                  "in the available knowledge base to "
                  "answer your question reliably.")
        if missing:
            answer += "\n\nInformation needed:\n"
            answer += "\n".join(f"- {item}" for item in missing)
        return {"answer": answer, "citations": []}
    chain = get_generation_chain()
    generated = chain.invoke({
        "query": state["query"],
        "evidence_status": status,
        "missing_information": "\n".join(state.get("missing_information", [])),
        "context": format_context(supporting_chunks)
    })
    chunk_lookup = {chunk["chunk_id"]: chunk for chunk in supporting_chunks}
    answer, cited_chunk_ids = resolve_cited_chunk_ids(generated, chunk_lookup)
    citations = []
    for chunk_id in cited_chunk_ids:
        chunk = chunk_lookup[chunk_id]
        metadata = chunk.get("metadata") or {}
        citations.append({
            "chunk_id": chunk_id,
            "document_id": chunk["document_id"],
            "title": chunk["title"],
            "source": chunk["source"],
            "source_type": chunk["source_type"],
            "url": chunk.get("url"),
            "synthetic": metadata.get("synthetic", False)
        })
    # Do not return an unsupported answer
    # when no valid citations are available
    if not citations:
        return {
            "answer": ("Relevant information was retrieved, "
                       "but I couldn't produce an answer "
                       "with valid source references."),
            "citations": []
        }
    return {"answer": answer, "citations": citations}


def handle_out_of_scope(state: TraceMindState):
    return {
        "answer": ("I'm TraceMind, a technical incident "
                   "investigation copilot. I can help with "
                   "Python backends, FastAPI, PyTorch, "
                   "PostgreSQL, Docker and AWS Lambda."),
        "citations": []
    }
