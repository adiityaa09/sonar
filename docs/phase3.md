# Phase 3 | Audio reranking

The experimental Audio button uses the Phase 2 query encoder and reranks its
top 100 vector matches. Hybrid stays the default. No audio playback or raw
waveform model is involved.

## Frozen test results

On 200 synthetic queries against 20,540 held-out tracks, both methods
recovered 22 sources in the first ten results.

| Model | Recall@10 | MRR@100 | nDCG@10 |
| --- | ---: | ---: | ---: |
| Phase 2 vector | 11% | 0.040977 | 0.052218 |
| Audio | 11% | 0.041074 | 0.052418 |

The small rank changes do not establish an improvement for listeners.
Queries were generated from metadata. A sound-based judgment set is still
needed. A reranker cannot rescue a source outside the candidate list.

## How it works

1. Fit a ridge regression from 518 FMA audio descriptors to centered MiniLM
   document vectors. Standardization, clipping to five standard deviations
   and the ridge fit use statistics from 65,753 fitting tracks. The penalty
   is 0.01 times the fitting count. Normalize each prediction to unit length.
2. Generate 384-dimensional vectors for 106,574 FMA rows. Only IDs returned
   by the database can appear in results. Live search uses the train split.
3. On 128 validation queries, use exact text retrieval within the validation
   artist partition. Select the positive audio coefficient with best nDCG@10
   from six values. The winner was 0.025, scoring 0.05253 against 0.05130
   for zero. Ties favor the smaller weight.
4. Add 0.025 times acoustic cosine similarity to text cosine similarity.
   This score is not a probability. Test and serving both use pgvector
   candidates. Return the requested number of tracks before explaining them.

## Reproduce locally

Use the [Phase 2 setup](../training/README.md) including its saved query pairs,
checkpoint, database and frozen test queries. Extract fma_metadata/features.csv
from your FMA metadata zip under data/raw/. From the repository root with the
backend environment active and backend on PYTHONPATH, run in order.

    python -m training.acoustics
    python -m training.rank
    python -m training.benchmark_audio

Restart the API after rebuilding. Select Audio or request
`/search?q=quiet%20piano&mode=audio&k=10`. This mode always loads minilm-v1
and requires the generated index and coefficient under training/artifacts.
Missing files return HTTP 503. Other modes can run without audio artifacts.
Keep those files local. Only the [aggregate report](../evals/results/phase3.json)
belongs in version control.
