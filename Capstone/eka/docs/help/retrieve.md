# Help: retrieval

## stage.retrieve — Retrieval
> Finding the few chunks most likely to contain the answer to a question.

**What it is.** Given a question, return a short ranked list of chunks. Only these reach the answering model.

**Why it matters.** The model can only answer from what it is given. If the right chunk is not retrieved, the best outcome is "I don't know" and the worst is a confident wrong answer.

**What to watch.** Retrieval hit rate first. When an answer is wrong, check whether the evidence was retrieved before blaming the model.

*Source: Week 6, Week 9 (failure diagnosis flow)*

## retrieve.dense — Dense (vector) retrieval
> Embed the question and return the chunks whose vectors are nearest to it.

**What it is.** Similarity search by meaning. The question is embedded with the same model as the chunks and the store returns the nearest k.

**When to use it.** Questions phrased differently from the document ("time off" for "annual leave"). It is the baseline retriever.

**When not to.** Alone, for exact terms the embedding model has not seen: form numbers, product codes, names. Keyword search handles those, which is why the two are combined later.

**What to watch.** Hit rate and mean reciprocal rank. A hit at rank 3 that a reranker could lift to rank 1 is a different problem from no hit at all.

**At your size.** One embedding call per question. The search itself costs nothing measurable.

*Source: Week 6, Week 9*

## retrieve.dense.k — Chunks returned (k)
> How many chunks are passed to the answering model.

A larger k raises the chance that the evidence is included, and raises token cost and the amount of irrelevant text the model must ignore. The KPI definition counts a hit within the top 3.

*Source: Week 6, Week 9*
