import pandas as pd
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Track


def load_tracks(session: Session, tracks: pd.DataFrame) -> None:
    statement = insert(Track.__table__).on_conflict_do_nothing(index_elements=["source_id"])
    for offset in range(0, len(tracks), 1000):
        batch = tracks.iloc[offset : offset + 1000].to_dict(orient="records")
        session.connection().execute(statement, batch)
