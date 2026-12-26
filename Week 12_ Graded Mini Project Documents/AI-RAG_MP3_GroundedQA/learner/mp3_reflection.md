# MP3 Reflection

## Grounding & abstention
All 3 questions that should get "I don't know" got it. But they were stopped in two different ways.

The boiling point question had nothing to do with the stories. Its score was very low, below my threshold of 0.30, so the code said "I don't know" without even asking the LLM.

The Moriarty and Mycroft questions sound like Sherlock Holmes questions, so they scored well above the threshold and went to the LLM. The LLM said "I don't know" because the prompt tells it to. The threshold did not stop them.

Mycroft even scored higher than the Julia Stoner question, which the stories can answer. So raising the threshold would not help. It would block good questions too. I kept 0.30 to catch clearly off-topic questions, and let the prompt handle the rest.

The assistant also said "I don't know" to 3 questions it should have answered. It found the right story each time, but not the part of the story with the answer. Only the top 3 chunks are used, and the answer was just below them.

## Citations
validate_citations did not catch anything. The model never made up a citation number. But there were two problems it cannot catch. Once, the model put all its citations at the end instead of after each sentence. Another time, it cited a real chunk, but the answer was still wrong (see surprise).

## Reading my eval table
The assistant never made things up, and it said "I don't know" every time it should. But it only answered half of the answerable questions properly. It refused too often.

The hit rate looks perfect but is misleading. It only checks if the right story was found, not the right part of the story. So questions where the answer was never found still count as hits.

What I would change: use the top 5 chunks instead of 3, so the answer has a better chance of getting in. And make the eval check the facts in the answer, not just which story was cited.

## One surprise
One question got a tick in my eval table, but the answer was wrong.

It asked what a machine was secretly used for. The model said it was used to press clay. That is what the villains told the engineer, but it was a lie. They were really making fake coins.

The model did not make anything up. It copied what its chunk said. The problem is that the chunk only had the lie. The chunk with the truth was not in the top 3, so the model never saw it.

All my checks passed, and the answer was still wrong. So my eval only checks that the answer cites the right story. It does not check that the answer is correct.
