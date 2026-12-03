"""Step 1: finding the text units to copy (AC-3, AC-4, AC-12)."""

from handtyping.analysis import TextUnit, find_text_units
from tests.fonts import MAIN_CMAP, MAIN_LIGATURES, MAIN_NON_TEXT, build_main_font


def units_by_text(font):
    units = find_text_units(font)
    by_text = {u.text: u for u in units}
    assert len(by_text) == len(units), "each text appears once"
    return by_text


def test_every_mapped_character_is_a_unit():
    by_text = units_by_text(build_main_font())
    for codepoint, glyph in MAIN_CMAP.items():
        assert by_text[chr(codepoint)] == TextUnit(chr(codepoint), glyph)


def test_umlaut_and_sharp_s_are_units():
    by_text = units_by_text(build_main_font())
    assert by_text["ä"].glyph == "adieresis"
    assert by_text["ß"].glyph == "germandbls"


def test_shared_glyph_gives_one_unit_per_character():
    by_text = units_by_text(build_main_font())
    assert by_text[" "].glyph == "space"
    assert by_text[" "].glyph == "space"


def test_ligatures_standing_for_text_are_units():
    by_text = units_by_text(build_main_font())
    for glyph, text in MAIN_LIGATURES.items():
        assert by_text[text] == TextUnit(text, glyph)


def test_discretionary_ligature_included():
    assert units_by_text(build_main_font())["ll"].glyph == "l_l"


def test_glyphs_without_text_are_skipped():
    glyphs = {u.glyph for u in find_text_units(build_main_font())}
    assert glyphs.isdisjoint(MAIN_NON_TEXT)


def test_exactly_the_expected_units():
    by_text = units_by_text(build_main_font())
    expected = {chr(cp) for cp in MAIN_CMAP} | set(MAIN_LIGATURES.values())
    assert set(by_text) == expected
