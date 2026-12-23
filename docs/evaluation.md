# Retrieval evaluation

## Method

The development suite in `tests/evaluation.json` consists of 40 synthetic questions: two with a predefined expected FAQ ID for each of 16 passages, plus eight deliberately unsupported queries. It is used to develop and test retrieval behavior, not an independently held-out benchmark. The default BM25 engine returns up to three passages after minimum score and minimum matched-term coverage checks.

- Top-1: expected passage ranked first, divided by answerable questions.
- Recall@3: expected passage appeared anywhere in the top three, divided by answerable questions.
- MRR@3: mean reciprocal rank of the expected passage, with zero for misses.
- Unsupported abstention: queries without an expected passage for which the retriever returned nothing.

## Results

| Metric | Result |
|---|---:|
| Answerable questions | 32 |
| Top-1 correct | 30 (93.75%) |
| Recall@3 | 31 (96.88%) |
| MRR@3 | 0.9531 |
| Unsupported abstention | 8/8 |

Run `python -m scripts.evaluate` to reproduce these results.

### Observed failures

- “Can I take a class without its prerequisites?” ranks F01 (enrolment) above F03 (prerequisites); F03 is second.
- “Who checks whether I am eligible for co-op?” returns no passage even though F13 covers co-op advising. The query coverage threshold is too strict for this paraphrase.

These are useful examples of why lexical matching is imperfect. Semantic embeddings or hybrid retrieval may improve coverage but need separate evaluation. Returning a passage does not guarantee that its content answers the question; abstention is a heuristic, not a safety guarantee.

## Verification

11 Python unit/API tests and 5 Node.js tests pass. The browser retrieval implementation matches the Python rank and rounded score for all 40 test questions. Model generation and failure fallback are tested using a mock HTTP response. The optional Chroma/BGE integration and actual model inference require downloaded models and have not been exercised in this environment.

No external user studies, actual office data, or model-generated answer-quality evaluation are included. Latency reported in the interactive demo is measured for each request; no device-specific model benchmark is claimed. Use `scripts/benchmark.py` for real model benchmarking.
