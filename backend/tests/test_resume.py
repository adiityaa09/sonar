import numpy as np
import pytest


@pytest.mark.integration
def test_resume_skips_completed_rows() -> None:
    from sqlalchemy import text

    from app.db import SessionLocal
    from app.ingest.embed import embed_batch
    from app.search.embedder import Vectors

    class Fake:
        def encode(self, sentences: list[str], **kwargs: object) -> Vectors:
            assert len(sentences) == 1
            return np.eye(1, 384, dtype=np.float32)

    with SessionLocal() as session:
        session.execute(
            text(
                "CREATE TEMP TABLE tracks (LIKE public.tracks INCLUDING GENERATED)"
                " ON COMMIT DROP"
            )
        )
        session.execute(
            text("""
            INSERT INTO tracks (id,source_id,title,artist,genre,tags,duration,license,split)
            SELECT n,n,'Title','Artist','unknown','{}',90,'','train'
            FROM generate_series(1,2) n
        """)
        )
        assert embed_batch(session, Fake(), 0, 1) == (1, 1)
        session.flush()
        assert embed_batch(session, Fake(), 0, 1) == (2, 1)
        session.flush()
        assert embed_batch(session, Fake(), 0) == (0, 0)
