# Sonar progress

- Done - Days 1 to 3 established the [catalog](docs/data.md) and
  [semantic search](docs/semantic-search.md). Day 4 added indexed keyword
  search and [hybrid fusion](docs/concepts/day4.md). All 44 tests passed,
  including 37 offline tests. The upgrade preserved all 103,019 embeddings.
  A live piano query produced 98 unique training tracks from two lists of
  50. Independent calculations matched their scores and order.
- In progress - Paused for Day 4 review.
- Known issues - First vector or hybrid request loads MiniLM. Genre and tags
  are both missing for 40,832 tracks. 87 licenses are blank. PostgreSQL uses
  Docker storage on C and local port 15432. Project and model cache are on D.
- Next - Day 5 evaluation after confirmation. Relevance remains unmeasured.
