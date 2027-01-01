# Phase 6 | Finding a song from imperfect wording

On the Lyrics screen, submit a short line. Switch off the checkbox to compare
the same input without alternatives. Choose a specific region if automatic
routing guesses the wrong language. Reinstall backend requirements when
updating an older checkout to include AnyAscii and pyspellchecker.

## How matching works

- Sonar normalizes whitespace and Unicode. It sends the original phrase to
  the chosen Apple storefront or two automatically selected storefronts.
- Script ranges and common words guide regional routing. Shared words can be
  ambiguous. The US and India are the default pair.
- With fuzzy search enabled, local dictionaries suggest up to two single-edit
  word corrections in English, French, Spanish, German or Portuguese. Small
  spelling maps cover some Romanized Hindi and Punjabi variants. AnyAscii
  can supply a Latin-script rendering. Transliteration can lose information.
- Other options include punctuation cleanup and shorter opening or ending
  phrases. Earlier options take priority. Matching first results across
  successful lists can skip short phrase probes.
- Each submission makes at most four catalog lookups. Apple receives the
  phrases used. Sonar combines ranks by title and artist with weights of
  1 for original queries, 0.9 for rewritten forms and 0.65 for short probes.
  A failed extra lookup leaves prior results available with a partial flag.

Only catalog metadata is returned. The system does not compare against a
local lyrics corpus. A common phrase may return covers or unrelated songs.
The MiniLM model remains specific to Discover. No FMA results are substituted.

## Live smoke test

Six public-domain examples used fixed US and French storefronts. Each pair
used identical input with expansion off and on. A hit required the expected
title within the first six, ignoring accents, punctuation and case.

| Example | Original rank | Fuzzy rank |
| --- | ---: | ---: |
| Amazing Grace, typo | 1 | 1 |
| Auld Lang Syne, wrong ending | Miss | 1 |
| Silent Night, two typos | Miss | Miss |
| Au clair de la lune | 1 | 1 |
| Frere Jacques, spelling variation | 1 | 1 |
| Amazing Grace, unchanged | 2 | 2 |

Original lookup found 4 of 6. Fuzzy lookup found 5 of 6. These are six
examples across five songs in two languages. They do not establish worldwide
accuracy. No user history or private query files were used. The offline tests
cover additional scripts, routing, caps, fallback and spelling behavior.
