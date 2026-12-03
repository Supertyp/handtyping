"""Step 5: the JSON mapping file (AC-3, AC-4)."""

import json
from datetime import datetime, timezone

import pytest

from handtyping.build import build_font
from handtyping.mapping import MAPPING_FORMAT_VERSION, mapping_json
from tests.fonts import MAIN_CMAP, MAIN_LIGATURES, build_main_font, build_plain_font, to_bytes

CREATED = datetime(2026, 12, 3, 10, 30, 0, tzinfo=timezone.utc)


def parse(cp: str) -> int:
    assert cp.startswith("U+")
    return int(cp[2:], 16)


@pytest.fixture(scope="module")
def built():
    result = build_font(to_bytes(build_main_font()))
    doc = json.loads(mapping_json(result, "abc123", CREATED))
    return result, doc


def test_header_fields(built):
    _, doc = built
    assert doc["format_version"] == MAPPING_FORMAT_VERSION == 1
    assert doc["id"] == "abc123"
    assert doc["created"] == "2026-12-03T10:30:00Z"
    assert doc["font"] == {"original_name": "Testfont", "output_name": "Testfont HT"}
    assert doc["copies_per_unit"] == 20


def test_every_character_has_twenty_codepoints(built):
    _, doc = built
    by_text = {u["text"]: u["codepoints"] for u in doc["units"]}
    for cp in MAIN_CMAP:
        assert len(by_text[chr(cp)]) == 20


def test_every_ligature_has_twenty_codepoints(built):
    _, doc = built
    by_text = {u["text"]: u["codepoints"] for u in doc["units"]}
    for text in MAIN_LIGATURES.values():
        assert len(by_text[text]) == 20


def test_units_match_the_font_exactly(built):
    result, doc = built
    texts = [u["text"] for u in doc["units"]]
    assert texts == list(result.mapping)  # same units, same order, no repeats
    for unit in doc["units"]:
        assert [parse(cp) for cp in unit["codepoints"]] == result.mapping[unit["text"]]


def test_codepoint_notation():
    result = build_font(to_bytes(build_plain_font(330)))  # reaches the supplementary PUA
    doc = json.loads(mapping_json(result, "x", CREATED))
    cps = [cp for u in doc["units"] for cp in u["codepoints"]]
    assert all(len(cp) == 6 for cp in cps if parse(cp) <= 0xFFFF)   # U+E4A1
    assert any(len(cp) == 7 for cp in cps)                           # U+F0012
    assert all(cp == "U+" + cp[2:].upper() for cp in cps)             # upper-case hex


def test_umlauts_are_readable_in_the_file(built):
    result, _ = built
    assert '"ä"' in mapping_json(result, "x", CREATED)
