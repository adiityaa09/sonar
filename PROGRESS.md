# Sonar progress

- Done - Days 1 to 5 built the catalog, three search modes and [baselines](docs/results.md).
  Day 6 added [optional explanations](docs/concepts/day6.md) via local Qwen,
  checked citations, disk caching, retries and a per-worker request limit.
  All 75 tests passed, including 68 offline tests. Ruff passed.
- Verification - Three live requests for piano (one per mode, k=3) preserved
  ranking and scores. Five results used Qwen and four used catalog fallbacks.
  The sixth explained request was rate limited. Plain search still returned 200.
- In progress - Paused for Day 6 review. Manual evaluation awaits user judgments.
- Known issues - Validation checks structured citations only. Cold CPU inference
  can take seconds. Genre and tags are both missing for 40,832 tracks and 87
  licenses are blank. PostgreSQL uses Docker storage on C and port 15432.
  Project, models and caches are on D.
- Next - Day 7 React UI, restricted development CORS, CI and final review
  after confirmation.
