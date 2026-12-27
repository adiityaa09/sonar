import pytest


@pytest.mark.integration
def test_keyword_fields_and_web_syntax() -> None:
    from sqlalchemy import text

    from app.db import SessionLocal
    from app.search.keyword import keyword_search

    with SessionLocal() as session:
        session.execute(
            text("""
            CREATE TEMP TABLE tracks (LIKE public.tracks INCLUDING GENERATED)
            ON COMMIT DROP
        """)
        )
        session.execute(
            text("""
            INSERT INTO tracks (id,source_id,title,artist,genre,tags,duration,license,split)
            VALUES (1,1,'Blue Sky','Nova','Jazz','{calm,piano}',90,'','train'),
                   (2,2,'Blue Moon','Star','Rock','{loud}',90,'','train'),
                   (3,3,'Blue Sky','Other','Jazz','{piano}',90,'','test')
        """)
        )

        def ids(query: str) -> list[int]:
            return [r.id for r in keyword_search(session, query, 10)]

        assert ids('"blue sky"') == [1]
        assert ids("NOVA jazz piano") == [1]
        assert ids("blue -jazz") == [2]
        assert set(ids("nova OR rock")) == {1, 2}
        assert ids("?!") == []
        assert ids("blue") == [1, 2]
        held_out = keyword_search(session, "blue", 10, split="test")
        assert [r.id for r in held_out] == [3]
        session.execute(text("UPDATE tracks SET tags=ARRAY['flute'] WHERE id=1"))
        assert ids("piano") == []
        assert ids("flute") == [1]


@pytest.mark.integration
def test_generated_column_and_gin_index() -> None:
    from sqlalchemy import text

    from app.db import engine

    with engine.connect() as connection:
        generated = connection.execute(
            text("""
            SELECT format_type(atttypid, atttypmod), attgenerated
            FROM pg_attribute
            WHERE attrelid = 'tracks'::regclass AND attname = 'search_vector'
        """)
        ).one()
        assert tuple(generated) == ("tsvector", "s")
        index = connection.scalar(
            text("""
            SELECT pg_get_indexdef(indexrelid) FROM pg_index
            WHERE indrelid='tracks'::regclass AND indisvalid
            AND indexrelid='tracks_search_gin_idx'::regclass
        """)
        )
        assert "USING gin (search_vector)" in index
