def build_document(title: str, artist: str, genre: str, tags: list[str]) -> str:
    return f"{title} by {artist}. Genre: {genre}. Tags: {', '.join(tags)}"
