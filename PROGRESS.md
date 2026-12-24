# Sonar progress

- Done - Day 1 foundations and Day 2 FMA import. Two runs and a database
  restart retained 103,019 tracks. All 14 tests and Ruff passed.
  See [catalog statistics](docs/data.md#verified-day-2-import).
- In progress - Paused for Day 2 review.
- Known issues - Windows bind mount writes failed during bulk loading. The
  Docker-managed volume works and uses Docker Desktop disk space on C.
  Local port is 15432. Genre and tags are both missing for 40,832 tracks.
- Next - Day 3 semantic search after confirmation.
