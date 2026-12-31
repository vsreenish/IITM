# Help: embedding

## stage.embed — Embedding
> Turning text into a list of numbers so that texts with similar meaning sit close together.

**What it is.** An embedding model maps each chunk, and later each question, to a vector. Search then becomes "which chunk vectors are nearest to the question vector?".

**Why it matters.** The model decides what "similar" means. A weak or mismatched model returns chunks that share words but not meaning. The same model must be used for chunks and questions.

**What to watch.** Retrieval hit rate, cost to embed the whole corpus, and time per question.

*Source: Week 6, Week 7, master class on embedding families*

## embed.fake-hash — Stand-in embedder (offline)
> Builds vectors from the words in the text. No model, no cost, same result every time.

**What it is.** Each word is hashed to a position in the vector. Texts that share words get similar vectors. It knows nothing about meaning: "holiday" and "annual leave" look unrelated to it.

**When to use it.** To prove the pipeline is wired up, and in tests, without an API key or network.

**When not to.** For any decision about quality. Its hit rate says nothing about a real model's.

**What to watch.** Only that runs complete and records are written. Runs using it are labelled as offline and are never compared with live runs.

**At your size.** Instant at any size.

*Source: Week 3 (fake model for tests), Milestone 1 (`--fake` baseline)*

## embed.fake-hash.dim — Vector length
> How many numbers in each vector. Fewer means more unrelated words collide.

A real model has a fixed length (1,536 for `text-embedding-3-small`). For the stand-in, a short vector makes different words share a position, which adds noise to the scores.

*Source: Week 7*

## embed.fake-hash.delay_ms — Simulated delay
> Pretend time per call in milliseconds, so latency tracking has something to measure.

When every model in a run is a stand-in, the clock is simulated: nothing actually waits, but the recorded latency includes this delay. When a real model is also in the run, the real clock is used and the stand-in really waits this long.

*Source: plan section 8*

## embed.openai-small — OpenAI text-embedding-3-small
> OpenAI's small embedding model: 1,536 numbers per vector, $0.02 per million tokens. Needs an API key.

**What it is.** A hosted model. The chunks, and later each question, are sent to OpenAI, which returns one vector for each. Unlike the stand-in it works from meaning: "holiday" and "annual leave" get vectors that point the same way.

**When to use it.** As the first real embedder, and as the baseline that other embedding models are compared with. It is the model the course's pipeline uses.

**When not to.** When the documents may not leave your machine: every chunk is sent to OpenAI. Then a model that runs locally is the choice.

**What to watch.** Retrieval hit rate against the stand-in's, the cost of embedding the documents (shown under "Built or reused"), and the time each question waits for its own embedding. The service does not return exactly the same numbers for the same text every time; they differ around the fourth decimal place. The embedding cache keeps the first vector of each chunk, so the chunks' vectors are the same in every run.

**At your size.** The 16 Northwind documents are about 18,000 tokens: well under one cent to embed, in a few seconds. Each chunk is sent once; later runs take its vector from the embedding cache.

*Source: Week 6 (first embeddings), Week 7 (`text-embedding-3-small` and `-large` compared)*

## concept.embedding-cache — Embedding cache
> Every embedding made so far, kept on disk so the same text is never sent to the same embedder twice.

**What it is.** A file that maps a text to its vector. A vector is kept under a key made from two things: the embedder with its settings, and the exact text of the chunk. Before a run embeds anything, it looks each chunk up here and sends the model only the chunks that are missing.

**What it saves.** Embedding is the paid, slow step of building an index. Trying a new retrieval or answer setting changes no chunk, so nothing is embedded again. Editing one document changes only that document's chunks. A new way of chunking embeds the chunks whose text is new, and those are then kept too.

**What it does not hold.** Answers. A changed document can never give a stale vector, because changed text has a different key. Questions are not kept either: each one is embedded when it is asked, so a run's latency is what a user would wait.

**Deleting.** One line per embedder. Deleting a line loses no results; the next run that needs those embeddings makes them, and pays for them, again. Delete when you want to measure the full cost of indexing, or to free disk space.

*Source: Week 6 and Week 7 (embedding cache: "don't re-embed the same chunk twice"), Week 10 (layer 3 of the cache stack)*

## concept.built-or-reused — Built or reused
> What building the index took in this run: which embeddings were made now, and which were used again.

**Chunking** is done again in every run. It is plain text cutting and takes very little time.

**Embedding** shows how many chunks were found in the embedding cache (reused) and how many were sent to the embedder (built), with what the built ones cost. A run that reused everything shows a cost of zero. That is the cost of this run, not the cost of indexing these documents from nothing.

**Vector store** shows whether the store was filled now (built) or used as it was (reused). The in-memory store is filled in every run, which takes no noticeable time. A store that stays on disk has to build its search structure once, which is slow for a large set.

**What to watch.** When you compare two runs, the indexing cost is only comparable if both built everything.

*Source: Week 6 and Week 7 (embedding cache), Week 7 (vector databases)*
