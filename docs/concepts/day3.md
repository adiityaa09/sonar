# Day 3 semantic search

A **document** combines a track's title, artist, genre and tags into one string.
A frozen MiniLM encoder turns that string into 384 numbers. These numbers form
an **embedding**. The same model and revision encode a listener's query so that
the two vectors can be compared.

**Normalization** scales each vector to unit length. Cosine similarity then
equals the dot product. PostgreSQL orders results by ascending cosine distance.
The API reports one minus that distance, so higher scores mean closer matches.
A score of 0.8 does not mean an 80% chance the listener likes the track.

**HNSW** is a graph index. It navigates between nearby vectors in layers to
find promising candidates without comparing every track. This can miss exact
neighbors. Comparing its output with an exhaustive scan checks the index.
Measuring whether listeners get relevant music is a separate evaluation.

**Checkpointing** makes long jobs recoverable. The loader commits 256 tracks
at a time. On restart it finds missing vectors through SQL NULL and skips
completed rows.

The frozen encoder indexes the evaluation corpus too. Development searches
return training tracks only. Never use the held-out partition to tune settings.
When genre and tags are missing, the model has little evidence about sound or
mood. The system has never listened to the audio.
