from app.models import Track

# Keep both retrieval modes on the same public metadata without fetching large vectors.
HIT_FIELDS = (
    Track.id,
    Track.source_id,
    Track.title,
    Track.artist,
    Track.album,
    Track.genre,
    Track.tags,
    Track.duration,
    Track.license,
)
