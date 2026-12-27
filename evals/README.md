# Evaluation protocol

Run from the project root after Day 4 setup with the backend venv active
and Docker running. Evaluation never needs a provider key.

```powershell
$env:PYTHONPATH = "$PWD\backend"
$env:HF_HOME = "D:\hf_cache"
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "10"
python -m evals.generate
python -m evals.run
# Only after adding real human judgments
python -m evals.run --manual
```

## Local generation prerequisites

Use the Windows CPU [llama.cpp b13735 archive](https://github.com/ggml-org/llama.cpp/releases/download/b13735/llama-b13735-bin-win-cpu-x64.zip)
under `D:\hf_cache\sonar\llama-b13735` with llama-server.exe and its DLLs.
Archive SHA-256 is `00c6c040dd4937e81dd1a0c9960a2e7c26d6b72eb80c0c69d4c42e1f679c21fc`.
Place [Qwen2.5 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf) under
`D:\hf_cache\sonar` using its original filename. Generation checks the model
digest, runs the server on loopback and shuts it down on exit.

## Frozen sample

Choose 200 test IDs by ascending SHA-256 of `sonar-v1/{source_id}` from the
1,653 tracks with tags and a known top genre. This favors well-described tracks.
Qwen sees only genre and up to 12 tags. We reject duplicates and normalized
whole-word overlap with any source tag or genre. Matching words from unrelated
tracks are allowed. Decoding suppresses initial tokens of forbidden words and checks the final
request again. This can also suppress unrelated words with shared prefixes.
A different generation seed retries rejected requests for
the same source. No source is replaced to improve retrieval scores.

Keep `queries_synthetic.jsonl` and `cache/` locally. Successful runs reuse the
file, interrupted runs reuse cached answers. Save a private backup of the query
file for exact comparisons. CPU sampling can differ across builds. Compare its
SHA-256 with the aggregate output before claiming a like-for-like improvement.

## Retrieval

All three methods search the same 20,540 held-out tracks through the backend
retrievers. The public API still searches training tracks. Retrieval depth
is 100, the API maximum. Hybrid fuses the first 50 from each list with RRF
constant 60. A missing target contributes zero. The reported MRR is bounded by
the returned list, equivalent to MRR@100, which excludes ranks beyond 100.
Recall and binary nDCG use rank 10. Average all queries equally, including misses.

Each synthetic query has one known positive, its source ID. Different songs
can be equally good answers. Rare or zero keyword hits are plausible because
generation deliberately bans exact descriptive words and PostgreSQL usually
requires all unquoted terms. Keep the evaluation fixed and use separate
training-side examples for development. Never tune with these held-out queries.

## Day 5 verification

The initial unconstrained pass failed the verbatim-word rule on every request.
After testing token suppression on invented examples, we applied it to the
same prompts and sources before scoring. All 200 final queries and source IDs
are unique, with no forbidden word overlap. There was no human quality review.
Token suppression cannot guarantee that a paraphrase sounds natural.

Two runs gave identical aggregate JSON. Only 4 of 200 requests produced any
keyword candidates (150 matches in total). None recovered their labeled source
in the returned ranking. Thus hybrid often shares the first 50 vector results
but loses the vector-only tail. This affects reciprocal rank beyond 50.

Manual results are written to evals/results/manual.json and docs/results_manual.md.



## Manual judgments

Copy queries_manual.template.jsonl to queries_manual.jsonl in this directory.
The empty row is a placeholder. Replace it with about 30 of your own distinct
natural-language requests, one JSON object per line. Save as UTF-8.

- Write each query before looking at results from the systems being compared.
- For relevant_source_ids, enter a nonempty JSON array of distinct integer FMA
  source IDs from test tracks you independently judge relevant. Use source_id,
  not the internal database id. Include multiple matches when justified.
- Use the same catalog and judgments for every method. Do not choose positives
  from one system's top results alone. Keep uncertain queries aside.
- Keep this file local. Do not tune models or prompts on these judgments.
  The runner rejects blank labels and IDs outside the held-out catalog.
