from typing import Literal

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Track(Base):
    __tablename__ = "tracks"
    __table_args__ = (CheckConstraint("split IN ('train', 'test')", name="ck_tracks_split"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(unique=True)
    title: Mapped[str]
    artist: Mapped[str]
    album: Mapped[str | None]
    genre: Mapped[str]
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    duration: Mapped[int]  # Seconds
    license: Mapped[str]
    split: Mapped[Literal["train", "test"]] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384))
