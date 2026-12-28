# Phase 2 | Fine-tuned query retrieval

Sonar recovered the labeled source track in the first ten results for 22 of
200 synthetic queries, up from 10. The improvement is 6 percentage points.
The query model is opt-in. The default API and original index are unchanged.

## Held-out comparison

Both encoders used the same 20,540 test documents and 200 query file.
The original model reproduced the [Phase 1 scores](results.md) on the live
index. Keyword search was unchanged at zero across all three metrics.

| Encoder and mode | Recall@10 | MRR@100 | nDCG@10 |
| --- | ---: | ---: | ---: |
| Original vector | 5.0% | 0.034263 | 0.033180 |
| Fine-tuned vector | 11.0% | 0.040977 | 0.052218 |
| Original hybrid | 5.0% | 0.033107 | 0.033180 |
| Fine-tuned hybrid | 11.0% | 0.040600 | 0.052218 |

Each query has one known positive. The 178 remaining top-ten misses may include
plausible alternatives. Both training and testing used Qwen descriptions of
tagged tracks, so improvements may reflect the generator's writing style.
This experiment does not establish a gain on real listener queries or new
artists. Manual relevance judgments are still pending.

## Checkpoint selection

Training used 512 fit queries. Validation used 128 queries against 16,726
documents from other training-side artists. These validation numbers use
exact search on a different corpus and should only be compared within this table.

| Epoch | Training loss | Recall@10 | MRR@100 | nDCG@10 |
| --- | ---: | ---: | ---: | ---: |
| Frozen | - | 0.093750 | 0.024875 | 0.038219 |
| 1 | 4.8912 | 0.125000 | 0.035688 | 0.051246 |
| 2 | 3.8374 | 0.101563 | 0.031671 | 0.041860 |
| 3 | 3.3602 | 0.109375 | 0.033291 | 0.044743 |
| 4 | 3.1134 | 0.117188 | 0.040118 | 0.051297 |

Epoch 4 narrowly led on the preselected nDCG metric. Epoch 1 recovered one
more source in its top ten, but epoch 4 ranked relevant results better overall.
Reloading the chosen checkpoint reproduced its validation metrics.
The run updated 3,548,928 parameters in MiniLM blocks 5 and 6. We compared the
shared weight tensors directly. Only those two blocks changed.

The [aggregate results](../evals/results/phase2.json) contain hashes for the
pairs, benchmark and weights. See the [training guide](../training/README.md)
for reproduction and local preview instructions.
