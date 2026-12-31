# Help: the corpus requirements

## corpus.documents — Number of documents
> Milestone 1 asks for 10 to 30 documents. 8 or 9 needs instructor sign-off.

**Why not fewer.** Under about 8 documents everything fits in the model's context window, the simplest retrieval always works, and you never meet the failures the programme is about.

**Why not more.** Past about 30, indexing runs get slow enough to break the try-measure-change loop, and the time goes into ingestion instead of retrieval.

*Source: Milestone 1 brief (corpus requirements), Milestone 1 guide section 5, filter 2*

## corpus.words — Words per document
> Each document should be 500 to 3,000 words.

**Under 500** a document is a single chunk. There is no decision about where to cut it, so chunking strategy has nothing to show.

**Over 3,000** the effects of where chunks are cut dominate everything else, and you end up tuning the splitter instead of evaluating the pipeline.

Counted over the whole file, as in your corpus design's conformance table.

*Source: Milestone 1 brief (corpus requirements), Milestone 1 guide section 5, filter 2*

## corpus.topics — Documents per major topic
> At least 5 documents in each major topic, so retrieval has to tell similar documents apart.

If leave policy lives in exactly one document, "find the leave document" is trivially easy and tells you nothing. With five overlapping HR documents the system has to pick the right one, and that is the thing being measured.

The topic is read from each document's `category`.

*Source: Milestone 1 brief (corpus requirements), Milestone 1 guide section 5, filter 2*
