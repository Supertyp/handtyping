"""Process an upload end to end: build the font, then store the result."""

from handtyping.build import build_font
from handtyping.storage import ResultStore, StoredResult


def process(font_bytes: bytes, store: ResultStore) -> StoredResult:
    """Raises FontRejected (and stores nothing) if the font can't be used."""
    result = build_font(font_bytes)
    return store.save(result)
