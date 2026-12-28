# Phase 2 | How Sonar learned to rank tracks

- **Embedding** means a list of numbers representing text. Sonar compares
  384 numbers per query with the stored numbers for each track.
- **Fine-tuning** updates a pretrained model using task examples. We changed
  only the last two transformer blocks on the query side. Track vectors
  stayed fixed, so we could reuse the index.
- **Contrastive learning** rewards a higher similarity score for the source
  track than for competing tracks. Other examples in a batch provide extra
  competitors.
- **Hard negatives** are tracks the original model ranked highly even though
  they were not the source. We used three per query. Some may actually be good
  recommendations because several tracks can match the same description.
- **Validation** chooses the checkpoint. Separate artists in fitting and
  validation reduce the chance of rewarding memorized artist names.
- **Testing** measures the selected checkpoint on unseen examples. Recall@10
  asks whether the source appeared in the first ten. MRR rewards an early
  first match. nDCG discounts matches farther down the list.

For 200 synthetic queries, 22 sources reached the top ten, up from 10.
The [results](../phase2.md) leave open whether listeners prefer the new ranking.
