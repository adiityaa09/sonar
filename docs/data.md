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

## Verified Day 2 import

The original FMA snapshot contained 106,574 records. We skipped one incomplete
record and 3,554 duplicate title and artist pairs. Two imports produced the
same row counts and aggregate row checksum. A restart retained all 103,019 tracks.

| Measure | Tracks |
| --- | ---: |
| Train | 82,479 |
| Held-out test | 20,540 |
| At least one tag | 22,670 (22.0%) |
| Missing top genre | 55,121 |
| Missing both genre and tags | 40,832 (39.6%) |

The most common known genres were Rock (13,560), Experimental (10,289),
Electronic (9,061) and Hip-Hop (3,442). For 40,832 tracks, the planned search
document has only title and artist as useful signals. Avoid inferring mood
from missing metadata.

## Missing licenses

87 of the 103,019 retained tracks have blank license text in the source.
The loader preserves those blanks. A non-null column alone does not imply
that every track has a known license.
