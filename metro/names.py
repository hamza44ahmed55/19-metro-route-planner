"""Finding the station somebody typed.

People type "shohadaa", "Al Shohadaa", "الشهداء" and "shohada" for the same
station, and a planner that only accepts the exact spelling is a planner that
tells them there is no route. Everything here folds a typed name to one key:
case, accents, hyphens, doubled spaces, the Arabic letter variants, and the
common transliteration differences (el/al, i/y, ee/i).
"""

from __future__ import annotations

import unicodedata

# The Arabic letters that have more than one way of being typed.
_ARABIC = {
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ٱ": "ا",
    "ة": "ه",
    "ى": "ي",
    "ؤ": "و",
    "ئ": "ي",
    "ء": "",
}

_DROP = set(range(0x064B, 0x0653)) | {0x0670, 0x0640}


def fold(text: str) -> str:
    """The key two spellings of one station share."""
    if not isinstance(text, str):
        raise TypeError("fold takes text")
    out = []
    for character in unicodedata.normalize("NFKD", text):
        if ord(character) in _DROP:
            continue
        if unicodedata.combining(character):
            continue
        character = _ARABIC.get(character, character)
        if character in "-–—_.":
            character = " "
        out.append(character)
    collapsed = " ".join("".join(out).lower().split())
    # "El Shohadaa" and "Al Shohadaa" are the same station to everybody but a
    # computer, and so are "Shohada" and "Shohadaa".
    words = ["al" if word == "el" else word for word in collapsed.split()]
    return " ".join(words)


def loose(text: str) -> str:
    """A second, looser key used when the exact folded key finds nothing."""
    key = fold(text)
    table = str.maketrans({"y": "i", "e": "i", "o": "u", "c": "k", "q": "k"})
    squeezed = key.translate(table)
    joined = "".join(squeezed.split())
    # "Al Shohadaa", "El Shohadaa" and "Shohadaa" are one station.
    # fold() already turned a leading "el" into "al", so one prefix is enough.
    for prefix in ("al",):
        if joined.startswith(prefix) and len(joined) > len(prefix) + 2:
            joined = joined[len(prefix):]
    return joined
