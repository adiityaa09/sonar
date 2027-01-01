# Sonar progress

- Done - Day 7 adds the React and TypeScript interface, local CORS and
  [automated checks](https://github.com/adiityaa09/sonar/actions). Phase 1
  implementation is complete. See [setup](README.md), [Day 7 notes](docs/concepts/day7.md)
  and [baseline results](docs/results.md).
- Verification - Chrome exercised all modes, ten explained cards, empty results,
  mobile layout and simulated throttling. GitHub Actions passed for the branch.
  The history scan found only type declarations and test fixtures among
  credential-pattern matches. Raw data, model weights and real keys stay local.
- In progress - Manual relevance evaluation awaits the author's [judgments](evals/README.md).
- Known issues - Synthetic queries favor records with richer metadata. First
  local inference can take seconds. Citation validation checks fields only.
  PostgreSQL uses Docker storage on C and port 15432. Project and model caches
  are on D. Audio playback is outside Phase 1.
- Done - Phase 2 trained a MiniLM query encoder on 512 examples and selected
  epoch four using 128 validation examples. Vector and hybrid Recall@10 rose
  from 5% to 11% on the [synthetic benchmark](docs/phase2.md). The original
  model remains the default. See [local setup](training/README.md).
- Done - [Phase 3](docs/phase3.md) adds optional acoustic reranking using
  FMA descriptors. Recall@10 matched Phase 2 at 11% on synthetic queries.
- Done - [Phase 4](docs/phase4.md) adds local conversational discovery,
  numbered track references, pagination and a tab-local chat interface.
- Pending - Human relevance judgments and conversational quality evaluation.
- Mainstream discovery launched with Indian and US Apple catalog
  lookup and Spotify search links. FMA models and evaluation stay separate.
- Lyrics now opens first. The two online screens use Apple song metadata only.
  The FMA research endpoints remain separate. No exact match guarantee.
- [Phase 5](docs/phase5.md) connects mainstream Discover to MiniLM v1.
  The ten-case comparison shows strong tag sensitivity. Independent
  mainstream relevance evaluation remains open.
- [Phase 6](docs/phase6.md) adds optional query expansion for lyrics and
  multilingual region hints. Live results remain catalog-dependent.
- [Phase 7](docs/phase7.md) adds browser-local preferences, optional Spotify
  history import and bounded personalized ranking. Listener evaluation is pending.
