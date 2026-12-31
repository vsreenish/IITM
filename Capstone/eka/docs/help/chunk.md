# Help: chunking

## stage.chunk — Chunking
> Cutting each document into pieces small enough to search and to hand to the answering model.

**What it is.** A document is too long to embed or to pass to a model whole, so it is cut into chunks. Retrieval then finds chunks, not documents.

**Why it matters.** A chunk that cuts a rule in half cannot answer a question about that rule, whatever the retriever or the model does later. Chunking mistakes show up as retrieval misses.

**What to watch.** Retrieval hit rate at section level, the number of chunks, and the smallest and largest chunk.

*Source: Week 6 (baseline), Week 8 (four strategies), master class on chunking*

## chunk.fixed — Fixed-size chunking
> Cut every N characters, with a small overlap, ignoring sentences and headings.

**What it is.** The simplest chunker: a window of `size` characters that steps forward by `size − overlap`.

**When to use it.** As the baseline that every other strategy has to beat, and for text with no structure.

**When not to.** Policies, tables and lists. A cut can land mid-sentence or mid-table, separating a rule from its number.

**What to watch.** Section-level hit rate against the sentence-aware chunker, and answers that quote half a sentence.

**At your size.** With about 16 short documents the cost difference between chunkers is nil. Choose on hit rate alone.

*Source: Week 6, day 1*

## chunk.fixed.size — Chunk size
> Characters per chunk. Smaller is more precise; larger keeps more context together.

Small chunks match a question closely but may leave out the sentence that completes the answer. Large chunks carry more context but dilute the match and cost more tokens at answer time. The course baseline is 500 characters.

*Source: Week 6, Week 7 chunk-size experiment*

## chunk.fixed.overlap — Overlap
> Characters repeated between one chunk and the next, so a sentence cut at a boundary survives whole in one of them.

More overlap means more chunks and more stored text for the same document. Must be smaller than the size. Around 10% of the size is a common start.

*Source: Week 6*

## chunk.sentence — Sentence-aware chunking
> Pack whole sentences up to a size limit; never cut inside a sentence.

**What it is.** The text is split into sentences, table rows and list items, and these are packed into a chunk until the next one would exceed `size`.

**When to use it.** Prose and policy documents. It is the chunker Milestone 2 asks for (about 500 characters).

**When not to.** Text with no sentence punctuation, such as logs or code, where it has nothing to split on.

**What to watch.** Section-level hit rate, and the smallest chunk: a very short chunk (a lone heading) matches many questions and answers none.

**At your size.** Cheap to try at every size. The Northwind documents have numbered sections, so compare with "keep sections apart" on and off.

*Source: Week 8, Milestone 2 brief*

## chunk.sentence.size — Chunk size
> Upper limit in characters. A chunk stops before the sentence that would exceed it.

Chunks are usually a little shorter than the limit because whole sentences are kept. A single sentence longer than the limit is cut hard.

*Source: Week 8*

## chunk.sentence.overlap_sentences — Overlapping sentences
> How many sentences from the end of one chunk are repeated at the start of the next.

Overlap helps when an answer depends on two neighbouring sentences that fall either side of a boundary. It increases the number of chunks. Zero is a sound default when chunks follow section boundaries.

*Source: Week 8*

## chunk.sentence.respect_sections — Keep sections apart
> When on, a chunk never spans two sections of a document.

Each "## " heading starts a new chunk, so a chunk covers one topic and can be cited as one section. Turning it off packs across headings, which gives more even sizes but mixes topics.

*Source: Week 8 (structure-aware chunking)*
