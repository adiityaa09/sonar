import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator
from sqlalchemy.exc import SQLAlchemyError

from app.api.schemas import SearchHit
from app.api.search import keyword_retrieve, ranked_tracks, retrieve
from app.llm.grounding import fallback
from app.llm.plan import Phrase
from app.search.checkpoint import query_encoder

router = APIRouter()


class Context(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: Phrase
    seen: list[PositiveInt] = Field(min_length=1, max_length=100)
    count: int = Field(ge=1, le=5)

    @model_validator(mode="after")
    def validate_page(self):
        if self.count > len(self.seen) or len(set(self.seen)) != len(self.seen):
            raise ValueError("Expected distinct IDs covering the latest page")
        return self


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    message: Phrase
    context: Context | None = None


class Reply(BaseModel):
    reply: str
    source: Literal["model", "catalog", "fallback"]
    context: Context | None
    results: list[SearchHit]


def catalog(query: str):
    return ranked_tracks(query, query_encoder, retrieve, keyword_retrieve, 100, "hybrid")


def respond(turn: Turn, service) -> Reply:
    ctx = turn.context
    message = turn.message
    previous = ctx.query if ctx else ""
    seen = ctx.seen if ctx else []
    source = "catalog"

    def note(text):
        return Reply(reply=text, context=ctx, results=[], source="catalog")

    reference = re.fullmatch(
        r"(why|explain|more like|similar to)\s*(?:track |number )?#?(\d{1,3})[?.!]?",
        message,
        re.I,
    )
    if reference:
        n = int(reference[2])
        if not ctx or not 1 <= n <= ctx.count:
            return note("Choose a track number from the latest results.")
        # Resolve the reference against live train-only results, never client metadata.
        selected = seen[-ctx.count :][n - 1]
        hit = next((h for h in catalog(previous) if h.source_id == selected), None)
        if hit is None:
            return note("That match is no longer available. Try a fresh search.")
        if reference[1].lower() in {"why", "explain"}:
            return note(f"{hit.title} by {hit.artist}. {fallback(hit).explanation}")
        query = " ".join([hit.genre if hit.genre != "unknown" else "", *hit.tags[:6]])
        query = query.strip()[:240] or hit.artist[:240]
    elif message.lower().strip("!?.") in {"more", "show more", "another", "more please"}:
        if not ctx:
            return note("Tell me a genre, artist or mood to start with.")
        query = previous
    else:
        try:
            plan = service.model().plan(previous, message)
            query = plan.query
            source = "model"
            if plan.action == "search" and query.casefold() != previous.casefold():
                seen = []
        except Exception:
            # Search still works when the optional local planner is unavailable.
            query = f"{previous} {message}".strip()[-240:].strip()
            source = "fallback"

    excluded = set(seen)
    matches = [hit for hit in catalog(query) if hit.source_id not in excluded][:5]
    if not matches:
        return note("No more matches here. Try a different mood or start a new chat.")
    context = Context(
        query=query, seen=(seen + [h.source_id for h in matches])[-100:], count=len(matches)
    )
    first = matches[0]
    return Reply(
        reply=f"Try {first.title} by {first.artist}. {fallback(first).explanation}",
        source=source,
        context=context,
        results=matches,
    )


@router.post("/chat")
def chat(turn: Turn, request: Request) -> Reply:
    request.app.state.chat_limit.check(request.client.host if request.client else "local")
    try:
        return respond(turn, request.app.state.explanations)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Catalog unavailable") from exc
