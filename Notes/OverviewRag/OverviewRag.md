---
created: 2026-12-30
updated: 2026-12-30
---
# RAG at a glance

One line for each concept from Weeks 6 to 10. A linked name has a full note. Baselines, KPIs and the other measuring ideas are in [Evaluation at a glance](../OverviewEvaluation/OverviewEvaluation.md).

## When to use RAG

| Concept | In one line | Week |
|---|---|---|
| The decision rule | Reach for RAG when knowledge updates faster than you can retrain, and the context is too big to fit in one prompt. | 6 |
| When RAG does not win | **Small, stable corpus:** paste it into the prompt. **Style or skill:** fine-tune. **Exact-match data such as an order status:** query the database. | 6 |

## The pipeline

| Concept | In one line | Week |
|---|---|---|
| Two passes | **Index time runs once:** documents, chunk, embed, store. **Query time runs for every question:** embed the question, retrieve, generate.<br>Both use the same store. | 6 |
| Documents | What goes in is what comes out. If the corpus cannot answer the golden questions, RAG cannot win. | 6 |
| Embedding | Text becomes a vector of numbers. Similar meaning gives similar vectors. | 6 |
| Vector store | In Week 6 a list in memory with a linear scan: fine for 100 chunks, slow past about 10,000. A vector database (Qdrant here) stores each vector with its payload. | 6, 8 |
| Cosine similarity | The angle between two vectors: 1.0 is the same meaning, 0 is unrelated. Chunks are ranked by score, not cut off at a fixed score. | 6 |
| Top-K | K = 3 is the default. A higher K gives more recall, but also more tokens and more noise. Measure it. | 6 |
| Grounded prompt | Answer only from the context. If the context does not answer, say "I don't have enough information." Cite the chunk numbers used. | 6 |
| Limits of naive RAG | Dumb chunking, one generic embedding model, linear scan, semantic search only, no metadata filter. Each one is a later week's lesson. | 6 |

## Chunking

| Concept | In one line | Week |
|---|---|---|
| Why chunk | Embedding models have a size limit, and you want to retrieve the relevant part of a document, not the whole document. | 6 |
| Size and overlap | **Too small:** not enough context. **Too large:** noisy retrieval and wasted context budget.<br>A small overlap keeps what lands on a boundary. Week 6 used 500 characters with 50 of overlap. | 6, 7 |
| Four strategies | Fixed-size cuts every N characters. Recursive tries paragraphs, then sentences, then N characters. Semantic cuts where the topic shifts and costs extra. Structure-aware splits at headings and is free. | 8 |
| Pick by document type | **Policies, technical docs and contracts:** structure-aware. **Articles:** recursive. **Research papers:** semantic, if the budget allows. **Chat logs and tickets:** fixed-size or recursive. | 8 |
| The takeaway | Coherent chunks give better answers; smaller chunks do not. The chunker often matters more than the embedding model. | 7, 8 |

## Embedding models

| Concept | In one line | Week |
|---|---|---|
| Three options | **`text-embedding-3-small`:** 1536 dimensions, $0.02 per million tokens. **`text-embedding-3-large`:** 3072 dimensions, $0.13, typically 1 to 3 points better hit rate. **`all-MiniLM-L6-v2`:** local, 384 dimensions, free, typically a few points worse. | 7 |
| The takeaway | For a corpus of this size the small model gets 90% of the way. Large is rarely worth 6.5 times the cost. | 7 |

## Ingestion

| Concept | In one line | Week |
|---|---|---|
| Parsing | One library per format: PyMuPDF for PDF (pdfplumber when tables matter), BeautifulSoup for HTML, python-docx for DOCX. | 8 |
| Scanned PDF | An image of text. The parser returns 0 characters. Exclude it, run OCR first, or find a text version. | 8 |
| Metadata | Attached to every chunk at ingestion: source, doc_title, doc_type, section_path, heading, heading_level, page, ingested_at, has_pii. Backfilling later is painful. | 8 |
| Metadata filter | Narrows the search before scoring, such as only chunks where doc_type is hr. | 8 |
| PII | Anything in the vector store is discoverable by anyone with retrieval access. Scrub at ingest time with three legs: regex for patterns (emails, phones), Presidio for names and places, and a manual audit of 10 random chunks. | 8 |
| Data residency | Where the embeddings are computed and stored, and whether that breaks a region's rules. Write the stance into the ADR. | 8 |

## Retrieval

| Concept | In one line | Week |
|---|---|---|
| Blind spots of dense search | Rare exact terms such as a policy ID, some synonyms, and multi-hop questions such as "compare X and Y". | 9 |
| BM25 | Keyword scoring. More occurrences of the term score higher, rarer terms count for more, and long chunks do not win automatically. | 9 |
| Hybrid search | Run BM25 and dense search together. Each covers the other's blind spot. Expect 5 to 15 points of precision@3 over dense alone on enterprise corpora. | 9 |
| Reciprocal Rank Fusion | Merges the two lists by rank, not raw score: add 1 / (k + rank) for each retriever, with k = 60. A chunk in both lists beats a chunk ranked first in one. | 9 |
| Why not a weighted sum | The scales differ. BM25 scores are unbounded and cosine runs from 0 to 1, so the weights do not mean what you think. | 9 |
| Two-stage retrieval | Cheap hybrid retrieval picks about 20 candidates. A cross-encoder reranks them and keeps the top 3. Expect another 3 to 10 points of precision@3. | 9 |
| Bi-encoder and cross-encoder | A bi-encoder embeds the query and the document separately, so document vectors are computed once and it scales. A cross-encoder reads the query and the document together: more accurate, but nothing can be pre-computed, so it only reranks. | 9 |
| Query rewriting | HyDE embeds a made-up answer, for vague queries. Multi-query retrieves for three paraphrases, for vocabulary mismatch. Step-back also retrieves for a more general question, for a specific question over a general corpus. Pick one by your failure pattern. | 9 |
| LlamaIndex | The same pipeline in 15 lines. Reach for it to compose many retrievers or to prototype fast. Stay from-scratch to learn, to debug, and to see every layer. | 9 |

## Running it

| Concept | In one line | Week |
|---|---|---|
| Context pruning | Going from top-5 to top-3 saves about 25% of the prompt tokens, if precision and recall hold. Prompt compression saves more but can drop groundedness sharply, so re-measure before shipping. | 10 |
| Three caching layers | **Semantic cache:** question to answer, on cosine 0.95 or more. **Provider prompt cache:** a discount on a stable prefix of 1,024 tokens or more. **Embedding cache:** (text, model) to vector.<br>The semantic cache gives most of the saving. | 10 |
| Semantic cache threshold | 0.95 is the default. Lower gives false hits: a wrong answer returned confidently. The lookup goes before retrieval. | 10 |
| Prompt order for caching | Stable content first (system prompt, few-shot examples). The question and the retrieved chunks last. | 10 |
| Cache invalidation | When a document is updated, clear the cache. Otherwise the old answer keeps being served. | 10 |
| KB lifecycle | Documents arrive, change and leave. In all three cases, never hard delete a chunk. | 10 |
| Tombstone | Mark the chunk with `deleted_at`; do not delete it. Every query filters to chunks where `deleted_at` is empty. This keeps old evaluations reproducible, makes rollback one line, and answers "when did this chunk disappear?". | 10 |
| `kb_version` | A field on every chunk. Bump it when the embedding model or the chunker changes, not when one document is updated. | 10 |
| Re-indexing | When the model or chunker changes: tombstone everything, ingest fresh, bump `kb_version`, clear the caches. | 10 |
| Data drift | Language shifts and old embeddings slowly retrieve worse. Real, but ignored at this corpus size. | 10 |
| Cold start | A new document has no golden questions yet, so its retrieval quality is unknown. Pre-warm with LLM-written questions, reviewed by hand. | 10 |

## Source

Slide decks for Weeks 6 to 10, in the `Slides` folder.
