# Phase 7 | Personalizing Discover

Open Discover and expand My taste. Add favorite artists and select genres
or moods. Submit a mood search. Toggle Personalize Discover results to
compare against the original MiniLM ranking. Compare catalog order still
shows the interleaved Apple results.

## Optional Spotify export

1. Request your data through [Spotify account privacy](https://www.spotify.com/account/privacy/).
   See [Spotify's export guide](https://support.spotify.com/us/article/understanding-your-data/).
2. Extract the archive locally. In My taste select the music streaming
   history JSON files together. Standard artistName / trackName / msPlayed
   and extended master_metadata_album_artist_name / master_metadata_track_name /
   ms_played rows are supported. Select one export format to avoid counting
   overlapping plays twice. Up to 40 files of 64 MiB each are accepted.
3. An import replaces the previous counts. The browser counts music entries
   of at least 30 seconds, ignoring explicitly flagged private sessions and
   podcasts. It saves up to 50 artist counts and displays the top ten.
   Select a name to put it in the artist filter. Submit to search for it.

No Spotify login or live sync is involved. No history file, song log or
profile is uploaded. Local storage under sonar.taste.v1 contains preferences,
artist names, aggregate counts and the toggle. It is visible to anyone using
this browser profile. Remove history deletes the imported counts. Reset
my taste removes the profile after confirmation. Searches still send search
terms or selected artists to Apple through Sonar.

## Ranking

Discover first ranks Apple metadata with MiniLM v1. Browser-side preferences
then promote matching tracks. Favorites contribute 3.5 positions. History
contributes up to 3, using log(1 + plays) relative to the most played artist.
Matching genre or editorial tags contribute 2 each up to 3. The total
adjustment is capped at 6 with ties resolved by original rank. Tags are
sparse and artist credit parsing is approximate. This step preserves all
candidates. It cannot introduce absent artists. Use the explicit artist
filter to search beyond the starter artists.

Lyrics, song lookup and catalog fallback bypass personalization. Preference
changes never retrain the model or require a new search.

## Checks

With Node 22.19 and the local API running, execute from the project root

    node --experimental-strip-types frontend/tests/evaluate-taste.mjs

Eight synthetic profiles shared four prompts. Each preferred one of the two
starter artists through both favorites and simulated history. Preferred
credits in the top five increased from 20/40 to 28/40. Seven of eight top
fives changed. The biggest promotion was five positions. Disabling the
profile restored the original order for all eight. Live catalog results can
change. This measures ranking behavior only. No user preference data or
human judgments went into the test.
