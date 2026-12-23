"""RAG pipeline with abstention and an explicitly labelled extractive fallback."""
import time

FALLBACK = "I couldn't find a sufficiently relevant passage in the fictional FAQ. For real university questions, contact the appropriate university office."

def answer_question(question, retriever, model=None):
    started = time.perf_counter()
    sources = retriever.search(question)
    retrieval_ms = round((time.perf_counter() - started) * 1000, 2)
    result = {"question": question, "sources": sources, "retrieval_ms": retrieval_ms,
              "mode": "retrieval", "answer": FALLBACK, "abstained": not bool(sources),
              "model_metrics": None, "notice": None}
    if not sources:
        return result
    if model is None:
        result["answer"] = sources[0]["answer"]
        return result
    try:
        generated = model.generate(question, sources)
    except Exception:
        result["answer"] = sources[0]["answer"]
        result["notice"] = "Local model unavailable. Showing the retrieved FAQ passage instead."
        return result
    result.update(mode="local_llm", answer=generated["answer"],
                  model_metrics={k: v for k, v in generated.items() if k != "answer"})
    return result
