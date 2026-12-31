"""embeddings.py — Step 3 of the pipeline: turn text into vectors.

An embedder turns each text into a list of numbers (a vector), so that texts
with a similar meaning get vectors that point in a similar direction.

Every embedder is one function with the same shape:

    embed(texts, settings, recorder)  →  one row of numbers per text, each row of length 1

This file holds:

    normalise, estimate_tokens    two helpers every embedder needs
    embed_openai_small            OpenAI's text-embedding-3-small

The offline stand-in embedder is in src/workbench/fakes.py.
"""
from __future__ import annotations

import numpy as np

from src.pipeline.calls import CallRecorder, TransientError
from src.pipeline.llm import failures_worth_retrying, openai_client
from src.rag.types import NoSettings

EMBED_SMALL = "text-embedding-3-small"      # 1,536 numbers per vector, $0.02 per million tokens

# How many texts go in one request. A large set of chunks is sent in several
# requests, so that no single request is too big for the service.
TEXTS_PER_REQUEST = 100


# ─── Helpers ────────────────────────────────────────────────────────────────

def normalise(vectors: np.ndarray) -> np.ndarray:
    """Scale each row to length 1.

    Once every vector has length 1, the dot product of two vectors is their
    cosine similarity, so "how similar?" is one multiplication.
    A row of zeros stays a row of zeros.
    """
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    lengths = np.where(lengths == 0, 1.0, lengths)      # avoid dividing by zero
    return vectors / lengths


def estimate_tokens(text: str) -> int:
    """A rough token count: about four characters per token in English."""
    return max(1, len(text) // 4)


# ─── OpenAI ─────────────────────────────────────────────────────────────────

def embed_openai_small(texts: list[str], settings: NoSettings, recorder: CallRecorder) -> np.ndarray:
    """One vector per text, from OpenAI's text-embedding-3-small. Needs OPENAI_API_KEY in .env."""
    return embed_with_openai(EMBED_SMALL, texts, recorder)


def embed_with_openai(model: str, texts: list[str], recorder: CallRecorder) -> np.ndarray:
    """Send the texts to an OpenAI embedding model, 100 at a time.

    Each request is one recorded model call. The service reports how many
    tokens it read, and the cost is worked out from that.
    """
    client = openai_client()
    rows: list[list[float]] = []

    for start in range(0, len(texts), TEXTS_PER_REQUEST):
        batch = texts[start:start + TEXTS_PER_REQUEST]

        def embed_the_batch():
            try:
                response = client.embeddings.create(model=model, input=batch)
            except failures_worth_retrying() as error:
                raise TransientError(f"{type(error).__name__}: {error}") from error

            vectors = [item.embedding for item in response.data]    # in the order of the batch
            tokens_in = response.usage.total_tokens
            tokens_out = 0
            return vectors, tokens_in, tokens_out

        rows += recorder.call_model("embed", model, embed_the_batch)

    return normalise(np.array(rows, dtype=np.float32))
