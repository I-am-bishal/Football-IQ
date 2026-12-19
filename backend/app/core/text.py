"""Text helpers shared by ingestion and search so both sides normalise identically."""

from __future__ import annotations

import re
import unicodedata

# Letters that NFKD does not decompose into base + combining mark.
_SPECIAL = str.maketrans({"ø": "o", "đ": "d", "ł": "l", "ß": "ss", "æ": "ae", "œ": "oe", "ð": "d", "þ": "th", "ı": "i"})
_WS = re.compile(r"\s+")


def normalize_text(value: str) -> str:
    """Lowercase, strip accents, collapse whitespace: 'Mbappé  ' -> 'mbappe'."""
    lowered = value.casefold().translate(_SPECIAL)
    decomposed = unicodedata.normalize("NFKD", lowered)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _WS.sub(" ", stripped).strip()


def escape_like(value: str) -> str:
    """Escape LIKE wildcards in user input (use with escape='\\\\')."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
