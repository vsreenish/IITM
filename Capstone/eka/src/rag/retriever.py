"""retriever.py — Step 5 of the pipeline: find the chunks most likely to hold the answer.

For now there is one way, dense retrieval: embed the question and ask the
vector store for the nearest chunks. Keyword (BM25), hybrid and reranked
retrieval are added in the retrieval lab.
"""
from __future__ import annotations

from pydantic import Field

from src.pipeline.calls import CallRecorder
from src.rag.types import Hit, Index, Settings


class DenseSettings(Settings):
    k: int = Field(3, ge=1, le=50)        # how many chunks to return


def retrieve_dense(question: str, index: Index, settings: DenseSettings,
                   recorder: CallRecorder) -> list[Hit]:
    """Embed the question, then return the k chunks whose vectors are closest to it."""
    question_vectors = index.embed([question], recorder)
    question_vector = question_vectors[0]

    return index.store.search(question_vector, settings.k)
