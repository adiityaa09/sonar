"""Local query rewriting only. No lyric collection or remote translation."""

import unicodedata
from functools import lru_cache

from anyascii import anyascii
from spellchecker import SpellChecker

# Require multiple function words to avoid changing names or romanized text blindly.
HINTS = {
    "hi": (
        "IN",
        "hai hain nahi nahin meri tera tere tu tum dil mera ho hum "
        "mujhe ki ke mein ko pyar nhi tm pyaar",
    ),
    "pa": ("IN", "mainu tenu tainu naal vich tera meri jatt ni da di nu ve"),
    "es": ("ES", "que una un la los por como mi las yo tu con en del para"),
    "fr": ("FR", "je tu le la les de des une dans avec pour sur et mon ma"),
    "pt": ("BR", "eu que uma meu minha voce você não nao com para da do"),
    "de": ("DE", "ich du der die das und wir ein ist nicht mit"),
    "en": (
        "US",
        "all how the a an of in to and my you i is it for that me on with be was your",
    ),
}
ROMAN = {
    "nhi": "nahi",
    "nahin": "nahi",
    "h": "hai",
    "mujhko": "mujhe",
    "pyaar": "pyar",
    "mai": "main",
    "tm": "tum",
    "tainu": "tenu",
    "mennu": "mainu",
}


def language(text):
    words = set(text.casefold().split())
    counts = {
        lang: len(words.intersection(hints.split())) for lang, (_, hints) in HINTS.items()
    }
    top = max(counts, key=counts.get)
    return top if counts[top] >= 2 and list(counts.values()).count(counts[top]) == 1 else None


def clean(text):
    text = unicodedata.normalize("NFKC", text).replace("’", "'")
    return " ".join(
        "".join(
            " "
            if unicodedata.category(c)[0] in "PS" and c != "'"
            else ""
            if unicodedata.category(c) == "Cf"
            else c
            for c in text
        ).split()
    )


@lru_cache(maxsize=2)
def dictionary(lang):
    return SpellChecker(language=lang, distance=1)


def corrected(text, lang):
    words = text.casefold().split()
    if lang in {"hi", "pa"}:
        return " ".join(ROMAN.get(w, w) for w in words)
    if lang not in {"en", "es", "fr", "de", "pt"}:
        return text
    checker = dictionary(lang)
    edits = 0
    for i, word in enumerate(words):
        if edits >= 2:
            break
        if 4 <= len(word) <= 18 and word.isalpha() and word not in checker:
            candidates = checker.candidates(word)
            if candidates:
                words[i] = max(sorted(candidates), key=checker.word_usage_frequency)
                edits += 1
    return " ".join(words)


def variants(text):
    phrase = clean(text)
    lang = language(phrase)
    options = [("spelling", corrected(phrase, lang)), ("punctuation", phrase)]
    roman = " ".join(anyascii(phrase).split())
    if not phrase.isascii():
        options.append(("transliteration", roman))

    words = phrase.split()
    if len(words) >= 6:
        n = min(8, len(words) // 2)
        options.extend([("opening", " ".join(words[:n])), ("ending", " ".join(words[-n:]))])
    elif len(words) == 1 and len(phrase) >= 10 and not phrase.isascii():
        options.extend(
            [("opening", phrase[: len(phrase) // 2]), ("ending", phrase[len(phrase) // 2 :])]
        )
    seen = {text.casefold()}
    for kind, value in options:
        if (
            4 <= sum(c.isalnum() for c in value)
            and len(value) <= 300
            and value.casefold() not in seen
        ):
            seen.add(value.casefold())
            yield kind, value
