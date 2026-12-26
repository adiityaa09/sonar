# Day 4 hybrid search

**Keyword search** finds words in the title, artist, genre and tags.
PostgreSQL turns these fields into a searchable list of terms and positions
called a tsvector. A generated column updates that list when metadata changes.
The simple configuration lowercases words and avoids English stemming, which
helps retain names. A GIN index maps each term to the rows containing it.

**Web search syntax** lets listeners quote a phrase, use OR for alternatives
or prefix a word with a minus sign to exclude it. PostgreSQL uses ts_rank to
order matching records.

**Vector search** compares the meaning of the query and each track document.
Its cosine scores use a different scale from keyword scores.

**Reciprocal rank fusion** combines positions. Sonar takes up to 50 tracks
from each ranking. Starting at rank 1, a track earns 1 / (60 + rank) from each
list that contains it. Absent tracks earn zero from that list.

For example, a track ranked second by keywords and first by vectors earns
1/62 + 1/61, about 0.0325. A track ranked first by keywords alone earns
1/61, about 0.0164. The shared result wins. Ties use the smaller track ID.

This combination can reward agreement while retaining tracks found by just
one method. Only evaluation can tell us which method serves listeners best.
