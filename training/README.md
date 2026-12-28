# Phase 2 | Fine-tuning text retrieval

Goal: improve the mapping from a listener's words to an existing track vector.
Only the MiniLM query encoder changes. The document encoder, indexed vectors,
keyword retrieval and reciprocal rank fusion stay fixed.

## Reproduce locally

Complete the [Windows setup](../README.md) and [local Qwen setup](../evals/README.md).
Use Python 3.12 with the backend environment, a populated database and the
original cached MiniLM revision. From the project root in PowerShell:

```powershell
.\backend\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "$PWD\backend"
$env:HF_HOME = "D:\hf_cache"
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "10"
docker compose up -d --wait
python -m training.prepare
python -m training.fit
```

Local artifacts are ignored by Git. Generation reuses cached replies and
validates the completed pairs file. A completed training run will not be
overwritten. Keep a private backup of training/artifacts and the exact
Phase 1 query file. Seeds help repeat a run but CPU results can vary.

## Training protocol

1. Select only the 82,479 original training tracks. Hash normalized artist names
   into five buckets, reserving one for validation. This yields 65,753 fit
   documents and 16,726 validation documents. Artist separation is internal to
   training. The original test split remains track-based.
2. Sample 512 fit and 128 validation tracks with distinct normalized artists
   and genre/tag signatures. Require a genre and tags. Generate a local Qwen
   query from each track's metadata using the existing paraphrase and leakage
   checks. No test query is used for fitting or checkpoint selection.
3. For each fit query rank frozen fit documents by cosine similarity. Exclude
   the labeled sources and the same artist. Skip four nearest remaining
   neighbors, then take three hard negatives. This heuristic reduces the
   risk of penalizing relevant music but cannot eliminate false negatives.
4. Fine-tune the last two MiniLM transformer blocks on CPU with AdamW. Use
   four epochs of 32-query batches, seed 42, learning rate 0.00003, weight
   decay 0.01 and gradient clipping at 1. Each query competes against the
   other batch positives and the unique mined negatives for the batch.
   Cross-entropy uses cosine similarities divided by temperature 0.05.
5. Select the best trained epoch by validation nDCG@10, breaking ties with
   MRR@100 and then the earlier epoch. Validation uses exact cosine search.
   Reload the saved weights to verify the winning scores.

## Frozen comparison

After checkpoint selection, run `python -m training.compare` once for the
final comparison. It checks the original query digest, source and query
separation, corpus size and keyword control, then writes aggregate metrics
to `evals/results/phase2.json`. The original baseline file stays unchanged.
Use the same 200 synthetic requests, 20,540 test tracks and production HNSW
settings as Day 5. Never use the resulting test metrics for tuning.

## Try the local candidate

With the venv active, run the following from the root in a new terminal.
Use the API for a side-by-side check. This starts a separate API on port 8001 for
comparison without interrupting the original service on 8000.

```powershell
$env:SONAR_QUERY_MODEL = "$PWD\training\artifacts\minilm-v1"
python -m uvicorn app.main:app --app-dir backend --port 8001
```

Open [candidate search](http://127.0.0.1:8001/search?q=quiet%20piano&mode=vector).
The React app uses port 8000. To use the candidate there, stop the original
API and start the command above on port 8000. Use only trusted locally trained
checkpoints. Remove the setting with `Remove-Item Env:SONAR_QUERY_MODEL` and
restart to restore the baseline.
