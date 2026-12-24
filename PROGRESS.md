# Sonar progress

- Done - Days 1 and 2 established the API and [FMA catalog](docs/data.md).
  Day 3 embedded 103,019 tracks, built the cosine HNSW index and verified
  training-only GET /search. All 35 tests passed, including 30 offline tests.
  See [measurements](docs/semantic-search.md) and [concepts](docs/concepts/day3.md).
- In progress - Paused for Day 3 review.
- Known issues - First search loads MiniLM and can take several seconds.
  Genre and tags are both missing for 40,832 tracks. 87 licenses are blank.
  Postgres uses Docker Desktop storage on C and local port 15432. Model cache,
  project, CSV and virtual environment are on D.
- Next - Day 4 keyword retrieval and reciprocal rank fusion after confirmation.
