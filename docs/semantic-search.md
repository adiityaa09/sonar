# Day 3 verification

The local CPU run used 10 threads on an Intel Core Ultra 5 225H. MiniLM
revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` encoded the frozen corpus.
The cache contained 91,567,913 bytes across ten files under D:\hf_cache.

- 103,019 vectors stored, including 82,479 training and 20,540 held-out tracks.
- Every vector has 384 dimensions. Maximum length error was below 0.00000013.
- End-to-end embedding command took 418.4 seconds. A rerun reported zero pending.
- HNSW creation took 47.4 seconds. PostgreSQL reported 201 MB for the index
  and 416 MB for the whole tracks relation including indexes.

## Training-only index check

We compared the top ten IDs from HNSW with exhaustive cosine search for
"quiet piano", "upbeat guitar rock" and "slow ambient electronic", in that order.
Both methods filtered to training tracks. The exhaustive query disabled index
scans locally. Timings below cover query execution and fetching IDs in Python
over 15 warm runs, excluding encoding.

| ef_search | Common IDs out of ten | Median milliseconds |
| ---: | --- | ---: |
| 40 | 9, 9, 9 | 2.01 |
| 100 | 10, 9, 9 | 3.72 |
| 200 | 10, 10, 10 | 6.67 |

The API uses 200 within each search transaction. Plans confirmed an HNSW scan.
The final local HTTP smoke test returned 1, 10 and 100 hits in descending score
order. All 100 distinct IDs belonged to training. The first request took 11.5
seconds in the final run and 20.2 seconds in an earlier process. Ten subsequent
requests for "quiet piano" with k=10 had a median of 18.1 ms in the final run.

This checks agreement with exhaustive retrieval on three examples. It cannot
establish general recall, perceived music relevance or production latency.
Day 5 will evaluate relevance separately.
