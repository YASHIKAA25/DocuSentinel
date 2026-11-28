# AI Evaluation

## Verified today

The current backend tests verify deterministic hash embeddings, lexical/vector RRF calculation, section-aware chunk behavior, prompt-injection boundary formatting, citation provenance, and abstention helper behavior. The complete test command and results are recorded in `TEST_REPORT.md`.

## Not measured

No labeled customer corpus or synthetic query/answer benchmark was run. There are no measured Recall@k, MRR/nDCG, citation precision, answer faithfulness, abstention calibration, contradiction detection quality, latency distribution, or token/cost results. No live Groq call was executed. Therefore no accuracy or performance claims are made.

## Recommended evaluation before pilot

Build a versioned synthetic corpus with known evidence spans, expected answerability, stale versions, conflicting statements, and prompt injection samples. Track retrieval Recall@5/MRR, citation precision/recall, grounded answer rubric scores, abstention precision/recall, and per-provider latency/token usage. Run the set on every embedding, prompt, chunking, and model change. Keep human review as the final decision point.
