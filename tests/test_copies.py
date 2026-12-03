"""Step 2: making real, unrecognisable glyph copies (AC-5, AC-6, AC-7, AC-12)."""

import random

import pytest
from fontTools.pens.recordingPen import DecomposingRecordingPen

from handtyping.analysis import find_text_units
from handtyping.copies import COPIES_PER_UNIT, make_copies
from tests.fonts import build_main_font, reload


def outline(font, glyph_name):
    glyph_set = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(pen)
    return pen.value


@pytest.fixture
def copied():
    font = build_main_font()
    original_order = list(font.getGlyphOrder())
    units = find_text_units(font)
    copies = make_copies(font, units, rng=random.Random(1))
    return font, original_order, units, copies


def test_twenty_copies_per_unit(copied):
    _, _, units, copies = copied
    assert COPIES_PER_UNIT == 20
    assert set(copies) == {u.text for u in units}
    assert all(len(names) == 20 for names in copies.values())


def test_copies_have_same_outline_and_advance(copied):
    font, _, units, copies = copied
    hmtx = font["hmtx"]
    for unit in units:
        for name in copies[unit.text]:
            assert outline(font, name) == outline(font, unit.glyph)
            assert hmtx[name][0] == hmtx[unit.glyph][0]


def test_umlaut_copy_matches_composite_original(copied):
    font, _, _, copies = copied
    assert outline(font, copies["ä"][0]) == outline(font, "adieresis")
    assert outline(font, copies["ä"][0]) != []


def test_copies_are_distinct_new_glyphs(copied):
    _, original_order, _, copies = copied
    all_copies = [n for names in copies.values() for n in names]
    assert len(all_copies) == len(set(all_copies))
    assert set(all_copies).isdisjoint(original_order)


def test_no_copy_is_composite(copied):
    font, _, _, copies = copied
    glyf = font["glyf"]
    for names in copies.values():
        for name in names:
            assert not glyf[name].isComposite()


def test_copy_names_do_not_reveal_original(copied):
    _, _, units, copies = copied
    for unit in units:
        for name in copies[unit.text]:
            assert unit.glyph not in name


def test_original_glyphs_unchanged(copied):
    font, original_order, _, _ = copied
    pristine = build_main_font()
    assert font.getGlyphOrder()[: len(original_order)] == original_order
    for name in original_order:
        assert outline(font, name) == outline(pristine, name)


def test_copies_of_one_unit_are_not_grouped_together(copied):
    """Glyph IDs must not reveal which copies belong together."""
    font, _, _, copies = copied
    order = font.getGlyphOrder()
    ids = sorted(order.index(n) for n in copies["a"])
    assert ids[-1] - ids[0] > len(ids) - 1


def test_font_with_copies_survives_save_and_reload(copied):
    font, _, units, copies = copied
    again = reload(font)
    for unit in units:
        name = copies[unit.text][0]
        assert outline(again, name) == outline(again, unit.glyph)


def test_each_run_gives_different_names():
    a = make_copies(build_main_font(), find_text_units(build_main_font()))
    b = make_copies(build_main_font(), find_text_units(build_main_font()))
    assert a["a"] != b["a"]

