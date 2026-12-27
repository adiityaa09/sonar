# Sonar retrieval baselines

Evaluated 200 synthetic queries against 20,540 held-out tracks. Each query has equal weight.

| Mode | Recall@10 | MRR | nDCG@10 | Queries with a top-10 hit |
| --- | ---: | ---: | ---: | ---: |
| keyword | 0.000000 | 0.000000 | 0.000000 | 0 |
| vector | 0.050000 | 0.034263 | 0.033180 | 10 |
| hybrid | 0.050000 | 0.033107 | 0.033180 | 10 |

MRR uses the first relevant rank in up to 100 returned hits. Missing hits score zero. Hybrid fuses the first 50 from each list.
See [evaluation protocol](../evals/README.md) for limitations.

Each source track is the only known positive. Other good matches
can count as misses. Sampling requires both tags and a known genre.
These scores measure source recovery on this sample, not listener
satisfaction. Manual judgments are reported separately when available.
