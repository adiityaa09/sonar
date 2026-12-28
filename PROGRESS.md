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
- Next - Review Phase 1. No model training or later-phase work has started.
