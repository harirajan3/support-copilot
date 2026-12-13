- Confirmed: "How many days do I have to get a refund?" puts refund_policy.md > Refund window at rank 1 (0.341).
  Same intent worded with "return" misses it from the top 5. Retrieval is sensitive to vocabulary.
- Candidate fixes to measure in Step 9 (one at a time, with before/after hit rate):
  1. Hybrid search (keyword + vector)
  2. Reranker over the top 10 results
  3. Query rewriting: ask the LLM to rephrase the question into 2-3 variants and merge the results
  4. Add "return" wording to the refund chunk (cheap, but it's tuning the data to the test)