# Help: vector store

## stage.store — Vector store
> Where chunk vectors are kept and searched.

**What it is.** A store holds each chunk's vector with its text and metadata, and answers "give me the k nearest vectors to this one".

**Why it matters.** Stores differ in whether search is exact or approximate, whether data survives a restart, whether results can be filtered by metadata, and how chunks are updated or deleted.

**What to watch.** Recall against an exact search, query latency, and time to build the index.

*Source: Week 6 (exact search), Week 7 (vector databases)*

## store.memory — In-memory exact search
> Keeps all vectors in memory and compares the question with every one of them.

**What it is.** A NumPy matrix of vectors. A search multiplies the question vector by the matrix and takes the top k. Nothing is approximated, so it never misses a neighbour.

**When to use it.** Small corpora, tests, and as the reference that approximate indexes are checked against.

**When not to.** When the data must survive a restart, when you need metadata filters or updates, or beyond roughly a hundred thousand vectors, where scanning everything gets slow.

**What to watch.** Query latency as the corpus grows. Recall is 100% by definition.

**At your size.** A few hundred chunks (250 at 500 characters): an exact scan takes well under a millisecond. A database is needed for persistence, filtering and lifecycle, not for speed.

*Source: Week 6, day 1*
