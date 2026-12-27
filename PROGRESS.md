# Sonar progress

- Done - Days 1 to 4 built the catalog and three retrieval modes. Day 5
  generated 200 local Qwen queries and scored 20,540 held-out tracks twice
  with identical [results](docs/results.md). Vector and hybrid each achieved
  5% Recall@10. See [evaluation notes](evals/README.md) for limitations.
- In progress - Paused for Day 5 review. Manual evaluation awaits the
  author's independent judgments. The empty template contains no labels.
- Known issues - Only 4 synthetic requests produced keyword candidates.
  Labels recognize only the originating track. 40,832 catalog records have
  neither genre nor tags and 87 licenses are blank. PostgreSQL uses Docker
  storage on C and local port 15432. Project and model caches are on D.
- Next - Day 6 grounded explanations after confirmation.
