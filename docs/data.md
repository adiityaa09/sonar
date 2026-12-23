# FMA metadata

Place the original FMA metadata file at `data/raw/tracks.csv`. Keep the two
header rows and the first column of track IDs intact. No audio is needed.
After [setup](../README.md), run from PowerShell:

```powershell
Set-Location D:\projects\sonar
docker compose up -d --wait
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m app.init_db
python -m app.ingest
```

## Cleaning rules

We trim text, skip missing titles or artist names, then keep the lowest
source ID for each exact, case-sensitive title and artist pair. This can
collapse distinct versions of a song. Empty albums become null, missing
genres become unknown and blank licenses stay blank. No license is inferred.
Track tags are parsed as Python list literals. We lowercase and trim strings,
ignore empty or non-string entries and treat malformed lists as untagged.

## Evaluation holdout

Hash the ASCII decimal source ID with SHA-256. Interpret the digest as an
unsigned big-endian integer. Remainder zero modulo five means test, otherwise
train. Expect roughly 80% train and 20% test. The exact ratio varies.

**Use test tracks only for evaluation.** Never train, tune, select prompts or
choose hyperparameters using this partition. Keep the split rule fixed when
comparing retrieval systems.

## Repeat runs

The loader inserts batches of 1,000 within one transaction. Existing source IDs
are skipped, so a rerun of the same file preserves rows and split assignments.
This is an initial import, not a sync. Changed or removed records in a newer
snapshot require separate handling. The summary covers the whole stored catalog
and reports the ten most frequent genres and the fraction with nonempty tags.
