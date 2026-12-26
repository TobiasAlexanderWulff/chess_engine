from __future__ import annotations

from .json_book import JSONBook
from .polyglot import PolyglotBook


def open_book(path: str | None):
    if not path:
        return None
    lower = path.lower()
    if lower.endswith(".json"):
        return JSONBook(path)
    if lower.endswith(".bin"):
        return PolyglotBook(path)
    # Try JSON, then Polyglot
    try:
        return JSONBook(path)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError):
        return PolyglotBook(path)
