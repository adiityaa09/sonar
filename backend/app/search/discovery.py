"""Route broad requests to mainstream artists and enrich known recordings."""

import re
from itertools import zip_longest

from app.api.mainstream import Song

# Editorial descriptions, not audio analysis or provider claims.
PROFILES = {
    "Arijit Singh": {
        "tum hi ho": "Hindi romantic heartbreak slow emotional rainy night",
        "channa mereya": "Hindi sad breakup heartbreak emotional farewell",
        "kesariya": "Hindi warm romantic love gentle",
        "apna bana le": "Hindi mellow romantic dreamy",
        "agar tum saath ho": "Hindi heartbreak quiet emotional piano",
        "chaleya": "Hindi dance romantic upbeat",
        "satranga": "Hindi love emotional longing",
    },
    "Shreya Ghoshal": {
        "teri ore": "Hindi gentle romantic duet",
        "param sundari": "Hindi party upbeat dance",
        "ghoomar": "Hindi festive traditional dance",
        "saibo": "Hindi soft acoustic romantic duet",
        "sun raha hai": "Hindi heartbreak sad emotional",
    },
    "Diljit Dosanjh": {
        "lover": "Punjabi romantic pop dance",
        "g.o.a.t.": "Punjabi confident energetic workout hip hop",
        "born to shine": "Punjabi energetic confident drive hip hop",
        "do you know": "Punjabi love mellow pop",
        "kini kini": "Punjabi party dance",
    },
    "Karan Aujla": {
        "tauba tauba": "Punjabi upbeat dance party",
        "softly": "Punjabi rhythmic dance pop",
        "winning speech": "Punjabi energetic workout hip hop",
        "admiring you": "Punjabi romantic smooth pop",
    },
    "The Weeknd": {
        "blinding lights": "synth pop neon upbeat night drive",
        "starboy": "dark electronic bass night drive",
        "save your tears": "bittersweet synth pop breakup",
        "the hills": "dark bass moody late night",
    },
    "Dua Lipa": {
        "levitating": "upbeat disco pop dance party",
        "dance the night": "disco pop dance party",
        "physical": "energetic pop workout",
        "don't start now": "upbeat disco dance breakup",
    },
    "Adele": {
        "someone like you": "sad breakup slow piano ballad",
        "hello": "emotional piano ballad longing",
        "easy on me": "soft piano reflective ballad",
        "rolling in the deep": "powerful soul breakup",
    },
    "Coldplay": {
        "yellow": "romantic alternative rock guitar",
        "the scientist": "melancholy sad piano rock ballad",
        "fix you": "hopeful emotional slow rock",
        "a sky full of stars": "uplifting electronic dance festival",
    },
}


def tags(song: Song) -> list[str]:
    title = re.split(r"\s+[([]|\s+-\s+", song.title.casefold())[0].strip()
    for artist, tracks in PROFILES.items():
        if artist.casefold() in song.artist.casefold() and title in tracks:
            return tracks[title].split()
    return []


def seeds(query: str) -> list[str]:
    text = query.casefold()
    named = [a for a in PROFILES if a.casefold() in text]
    if named:
        return named[:2]
    if re.search(r"\b(punjabi|panjabi|bhangra)\b|ਪੰਜਾਬੀ", text):
        return ["Diljit Dosanjh", "Karan Aujla"]
    if re.search(r"\b(hindi|bollywood|desi)\b|हिंदी|हिन्दी", text):
        return ["Arijit Singh", "Shreya Ghoshal"]
    if re.search(r"\b(jazz|metal|classical|reggae|country|k-pop|techno|rap)\b", text):
        return [query]
    if re.search(r"\b(party|dance|workout|gym|drive|night|upbeat|disco|pop)\b", text):
        return ["The Weeknd", "Dua Lipa"]
    if re.search(r"\b(sad|slow|quiet|calm|soft|relax|heartbreak|piano|rainy|chill)\b", text):
        return ["Adele", "Coldplay"]
    return [query]


def pool(groups: list[list[Song]]) -> list[Song]:
    seen = set()
    songs = []
    for row in zip_longest(*groups):
        for song in row:
            if song is None:
                continue
            key = (song.title.casefold(), song.artist.casefold())
            if key not in seen:
                seen.add(key)
                songs.append(song)
    return songs
