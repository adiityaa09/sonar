"""Find candidate recordings from a remembered line, without consulting the FMA index."""

import re
from unicodedata import normalize

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api.mainstream import Song, store
from app.search.fragments import HINTS, clean, language, variants

router = APIRouter()
SCRIPT = [
    (r"[ऀ-෿]", "IN"),
    (r"[ぁ-ヿ]", "JP"),
    (r"[가-힣]", "KR"),
    (r"[一-鿿]", "TW"),
    (r"[؀-ۿ]", "AE"),
    (r"[ก-๛]", "TH"),
    (r"[Ѐ-ӿ]", "UA"),
    (r"[א-ת]", "IL"),
    (r"[Α-ω]", "GR"),
]


class Fragment(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    words: str = Field(min_length=1, max_length=300)
    region: str = "auto"
    fuzzy: bool = True


class Matches(BaseModel):
    songs: list[Song]
    searched: list[str]
    partial: bool
    methods: list[str]


def regions(text, region):
    if region != "auto":
        if not re.fullmatch("[A-Z]{2}", region):
            raise HTTPException(422, "Select a supported region")
        return [region]
    primary = next((code for pattern, code in SCRIPT if re.search(pattern, text)), "IN")
    lang = language(clean(text))
    if primary == "IN" and lang and not re.search(r"[ऀ-෿]", text):
        primary = HINTS[lang][0]
    return [primary, "US"] if primary != "US" else ["US", "IN"]


def combine(lists, weights=None):
    # Fuse per-store ranks. Collapse alternate album releases of the same recording.
    votes = {}
    songs = {}
    if weights is None:
        weights = [1.0] * len(lists)
    for rows, weight in zip(lists, weights, strict=True):
        seen = set()
        for rank, song in enumerate(rows):
            title = re.split(r"\s+\(from\s+", song.title.casefold())[0]
            key = (title, song.artist.casefold())
            if key in seen:
                continue
            seen.add(key)
            votes[key] = votes.get(key, 0) + weight / (2 + rank)
            songs.setdefault(key, song)
    return [songs[key] for key in sorted(votes, key=votes.get, reverse=True)[:6]]


@router.post("/identify")
def identify(fragment: Fragment) -> Matches:
    text = " ".join(normalize("NFC", fragment.words).split())
    if sum(c.isalnum() for c in text) < 4:
        raise HTTPException(422, "Try a longer line")
    markets = regions(text, fragment.region)
    searched, lists, weights, methods = [], [], [], []
    failure = None

    def lookup(term, country, method, weight):
        nonlocal failure
        try:
            rows = store.search(term, country)
        except HTTPException as exc:
            failure = exc
            return
        if country not in searched:
            searched.append(country)
        if method not in methods:
            methods.append(method)
        lists.append(rows)
        weights.append(weight)

    for country in markets:
        lookup(text, country, "original", 1.0)
        if failure and failure.status_code == 429:
            break
    if failure and not searched:
        raise failure

    if fragment.fuzzy and not failure:
        for method, alternative in variants(text):
            if len(lists) >= 4:
                break
            short = method in {"opening", "ending"}
            # Never displace an agreed first choice with short, ambiguous fragments.
            if short and len(lists) > 1 and all(rows for rows in lists):
                leaders = {
                    (rows[0].title.casefold(), rows[0].artist.casefold()) for rows in lists
                }
                if len(leaders) == 1:
                    break
            lookup(alternative, markets[0], method, 0.65 if short else 0.9)
            if failure:
                break

    return Matches(
        songs=combine(lists, weights),
        searched=searched,
        partial=failure is not None,
        methods=methods,
    )
