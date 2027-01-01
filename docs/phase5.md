# Phase 5 | Mainstream discovery

Open Discover and try "Sad Hindi songs for a late night drive". Compare
catalog order reorders the same candidates without another request. Use
Limit to an artist for artists outside the starter set. Lyrics and exact
song or artist lookup keep their own ranking.

## Retrieval and ranking

1. POST /discover accepts query (up to 240 characters), country (IN by
   default or US) and an optional artist. Explicit artist searches filter
   the artist credit by a case-insensitive substring.
2. Rules select up to two artist searches for recognized moods and styles.
   The eight starting artists are Arijit Singh, Shreya Ghoshal, Diljit
   Dosanjh, Karan Aujla, The Weeknd, Dua Lipa, Adele and Coldplay. For
   unrecognized requests, the phrase itself goes to Apple. A request
   mentioning an unrecognized artist and a known mood can select the mood
   instead. Use the artist field to override this.
3. Interleave up to 15 tracks per search and remove duplicate title and
   artist pairs. This defines catalog order. Only Apple results can appear.
4. Build documents from title, artist, genre and editorial tags for selected
   songs. The frozen MiniLM encoder embeds documents. The Phase 2 checkpoint
   embeds the request. Rank by cosine similarity in 384 dimensions. This
   uses metadata only. No audio analysis, personalization or new training.
5. The response includes ranking, sources, partial and songs. Each song
   includes catalog_rank and cues. Model failure displays catalog order.
   The first local model load can take a while.

## Local requirements

Use the [Phase 2 checkpoint](../training/README.md) under
training/artifacts/minilm-v1 and the original cached MiniLM model.
Run the initialized API and UI as described in the [README](../README.md).
No FMA database is required for this route. The weights stay local.

## Editorial comparison

Run `python -m evals.discovery` from the repository root with the backend
environment and backend on PYTHONPATH. Live storefront results may change.
See the [aggregate report](../evals/results/phase5.json).

| Ranking | Top-five hits | MRR | nDCG@10 |
| --- | ---: | ---: | ---: |
| Interleaved catalog | 4/10 | 0.162 | 0.168 |
| Original MiniLM with tags | 8/10 | 0.608 | 0.642 |
| Tuned MiniLM with tags | 7/10 | 0.717 | 0.682 |
| Tuned MiniLM without tags | 2/10 | 0.127 | 0.171 |

A hit means at least one selected title prefix appeared in the top five.
Two requests had no selected title in the returned pool and count as misses.
Of 291 song appearances across the requests, 51 carried editorial tags.
These ten requests and target titles were hand-picked and overlap the tag
definitions. This favors annotated tracks. The test checks the integration
and illustrates the value of metadata. It cannot establish general listener
preference or a consistent advantage from fine-tuning. A larger independently
judged mainstream dataset is needed.
