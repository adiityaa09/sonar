"""Find candidate recordings from a remembered line, without consulting the FMA index."""

import re
from unicodedata import normalize

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api.mainstream import Song, store

router = APIRouter()
REGIONS = {
    "IN",
    "US",
    "GB",
    "CA",
    "AU",
    "FR",
    "DE",
    "IT",
    "ES",
    "MX",
    "BR",
    "JP",
    "KR",
    "TW",
    "HK",
    "ID",
    "PH",
    "TH",
    "VN",
    "TR",
    "ZA",
    "NG",
    "EG",
    "AE",
    "SA",
    "PL",
    "NL",
    "SE",
    "CO",
    "AR",
    "PK",
    "UA",
    "PT",
    "IL",
    "MY",
    "NZ",
    "SG",
    "CL",
    "PE",
    "GR",
    "KE",
    "IE",
    "AT",
    "CH",
    "BE",
}
SCRIPT = [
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


class Matches(BaseModel):
    songs: list[Song]
    searched: list[str]
    partial: bool


def regions(text, region):
    if region != "auto":
        if region not in REGIONS:
            raise HTTPException(422, "Select a supported region")
        return [region]
    primary = next((code for pattern, code in SCRIPT if re.search(pattern, text)), "IN")
    return [primary, "US"]


def combine(lists):
    # Fuse per-store ranks. Collapse alternate album releases of the same recording.
    votes = {}
    songs = {}
    for rows in lists:
        seen = set()
        for rank, song in enumerate(rows):
            title = re.split(r"\s+\(from\s+", song.title.casefold())[0]
            key = (title, song.artist.casefold())
            if key in seen:
                continue
            seen.add(key)
            votes[key] = votes.get(key, 0) + 1 / (2 + rank)
            songs.setdefault(key, song)
    return [songs[key] for key in sorted(votes, key=votes.get, reverse=True)[:6]]


@router.post("/identify")
def identify(fragment: Fragment) -> Matches:
    text = " ".join(normalize("NFC", fragment.words).split())
    if sum(c.isalnum() for c in text) < 4:
        raise HTTPException(422, "Try a longer line")
    searched, lists = [], []
    failure = None
    for country in regions(text, fragment.region):
        try:
            rows = store.search(text, country)
        except HTTPException as exc:
            failure = exc
            if exc.status_code == 429:
                break
            continue
        searched.append(country)
        lists.append(rows)
    if failure and not searched:
        raise failure
    return Matches(songs=combine(lists), searched=searched, partial=failure is not None)
