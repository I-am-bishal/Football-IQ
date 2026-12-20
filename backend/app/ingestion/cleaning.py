"""Field-level parsing and cleaning. Each parser either returns a clean value or raises RowError with a reason."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

from app.ingestion.spec import NULL_TOKENS

_WS = re.compile(r"\s+")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_DATE_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$")
_INT_LIKE = re.compile(r"^[+-]?\d+(\.0+)?$")


class RowError(Exception):
    """The row can't be imported. The message becomes the recorded rejection reason."""


def clean_text(value: str | None) -> str:
    """NFC-normalise, drop control characters, collapse whitespace."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", value)
    text = _CONTROL.sub("", text)
    return _WS.sub(" ", text).strip()


def is_null(value: str | None) -> bool:
    return value is None or clean_text(value).casefold() in NULL_TOKENS


def required_text(value: str | None, field: str, max_len: int) -> str:
    text = clean_text(value)
    if not text or text.casefold() in NULL_TOKENS:
        raise RowError(f"missing {field}")
    if len(text) > max_len:
        raise RowError(f"{field} longer than {max_len} characters")
    return text


def optional_text(value: str | None, max_len: int) -> str | None:
    if is_null(value):
        return None
    text = clean_text(value)
    if len(text) > max_len:
        raise RowError(f"value longer than {max_len} characters")
    return text


def parse_date(value: str | None, field: str) -> date:
    """ISO dates only (YYYY-MM-DD, optionally followed by a time). dd/mm/yyyy vs mm/dd/yyyy can't be told apart, so it's refused."""
    text = clean_text(value)
    if not text or text.casefold() in NULL_TOKENS:
        raise RowError(f"missing {field}")
    m = _DATE_TIME.match(text)
    if not m:
        raise RowError(f"{field} '{text[:30]}' is not an ISO date (YYYY-MM-DD)")
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%d").date()
    except ValueError:
        raise RowError(f"{field} '{text[:30]}' is not a real calendar date") from None


def parse_int(value: str | None, field: str, lo: int, hi: int) -> int:
    text = clean_text(value)
    if not text or text.casefold() in NULL_TOKENS:
        raise RowError(f"missing {field}")
    if not _INT_LIKE.match(text):
        raise RowError(f"{field} '{text[:30]}' is not a whole number")
    n = int(float(text))
    if not lo <= n <= hi:
        raise RowError(f"{field} {n} outside the plausible range {lo}..{hi}")
    return n


def optional_int(value: str | None, field: str, lo: int, hi: int) -> int | None:
    return None if is_null(value) else parse_int(value, field, lo, hi)


def optional_float(value: str | None, field: str, lo: float, hi: float) -> float | None:
    if is_null(value):
        return None
    text = clean_text(value)
    try:
        x = float(text)
    except ValueError:
        raise RowError(f"{field} '{text[:30]}' is not a number") from None
    if x != x or x in (float("inf"), float("-inf")):
        raise RowError(f"{field} is not finite")
    if not lo <= x <= hi:
        raise RowError(f"{field} {x} outside the plausible range {lo}..{hi}")
    return x
