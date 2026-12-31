"""metrics.py — retrieval measurements that need no model call.

Two things are measured here:

    evidence_found    did the search bring back the place where the answer lives?
    percentile        the P50 and P95 of a list of latencies
"""
from __future__ import annotations

from src.eval.golden import split_source
from src.rag.types import Hit


def evidence_found(hits: list[Hit], expected_sources: list[str]) -> dict:
    """Compare what was retrieved with where the answer is known to live.

        hit_doc           every expected document is among the retrieved chunks
        hit_section       every expected section is covered by a retrieved chunk (stricter)
        section_recall    the share of the expected sections that were found
        reciprocal_rank   1 / rank of the first chunk that covers an expected section
                          (1.0 = it came first, 0.5 = second, 0 = it never came)
    """
    expected = [split_source(ref) for ref in expected_sources]    # (doc_id, section_id) pairs

    # hit_doc: are all the expected documents there?
    expected_documents = {doc_id for doc_id, _ in expected}
    retrieved_documents = {hit.chunk.doc_id for hit in hits}
    hit_doc = expected_documents <= retrieved_documents

    # hit_section and section_recall: is each expected section covered by some chunk?
    sections_found = []
    for doc_id, section_id in expected:
        covered = any(covers(hit, doc_id, section_id) for hit in hits)
        sections_found.append(covered)

    # reciprocal_rank: how far down the list is the first useful chunk?
    first_useful_rank = None
    for hit in hits:
        is_useful = any(covers(hit, doc_id, section_id) for doc_id, section_id in expected)
        if is_useful:
            first_useful_rank = hit.rank
            break

    return {
        "hit_doc": hit_doc,
        "hit_section": all(sections_found),
        "section_recall": sum(sections_found) / len(sections_found),
        "reciprocal_rank": 1.0 / first_useful_rank if first_useful_rank else 0.0,
    }


def covers(hit: Hit, doc_id: str, section_id: str | None) -> bool:
    """Does this chunk come from the document, and overlap the section?

    A reference with no section (section_id is None) is satisfied by any chunk
    of the document.
    """
    if hit.chunk.doc_id != doc_id:
        return False
    return section_id is None or section_id in hit.chunk.section_ids


def percentile(values: list[float], percent: float) -> float:
    """The nearest-rank percentile, as used throughout the course.

    Sort the values and take the one `percent` of the way along:
    percentile([1, 2, ..., 20], 95) → 20.
    """
    if not values:
        raise ValueError("percentile of no values")

    ordered = sorted(values)
    position = int(len(ordered) * percent / 100)
    position = min(position, len(ordered) - 1)
    return ordered[position]
