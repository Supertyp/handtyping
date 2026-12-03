"""Step 4: building the output font (AC-5, AC-10, AC-16, AC-17, spec item 7).

Rendering checks use HarfBuzz, the text shaping engine used by browsers,
so "displays" means what a real renderer actually draws.
"""

from io import BytesIO

import ots
import pytest
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from handtyping.analysis import find_text_units
from handtyping.build import NAME_SUFFIX, build_font
from handtyping.placement import BMP_PUA, SUPPLEMENTARY_PUA_A
from tests.fonts import KERN_A_F, build_main_font, build_plain_font, to_bytes


def outline_by_gid(font, gid):
    glyph_set = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[font.getGlyphName(gid)].draw(pen)
    return pen.value


def shape(font_bytes, text, features=None):
    """Return [(glyph id, advance)] that HarfBuzz draws for `text`."""
    hb_font = hb.Font(hb.Face(font_bytes))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, features or {})
    return [(i.codepoint, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


@pytest.fixture(scope="module")
def main():
    original_bytes = to_bytes(build_main_font())
    result = build_font(original_bytes)
    return original_bytes, result, TTFont(BytesIO(result.font_bytes))


def test_every_pua_codepoint_draws_its_original(main):
    original_bytes, result, out = main
    original = TTFont(BytesIO(original_bytes))
    for text, codepoints in result.mapping.items():
        # What the original font draws for this text (one glyph: char or ligature).
        [(orig_gid, _)] = shape(original_bytes, text, {"dlig": True})
        # The glyph's own advance width. (A renderer shows a combining mark
        # such as U+0308 with zero width after a letter; its PUA copy is a
        # plain character, so it is shown with the glyph's own width.)
        orig_adv = original["hmtx"][original.getGlyphName(orig_gid)][0]
        for cp in codepoints:
            [(gid, adv)] = shape(result.font_bytes, chr(cp))
            assert gid != orig_gid
            assert adv == orig_adv
            assert outline_by_gid(out, gid) == outline_by_gid(original, orig_gid)


def test_original_characters_draw_as_before(main):
    original_bytes, result, out = main
    original = TTFont(BytesIO(original_bytes))
    sample = "aä ßfi ffi llaf"
    before = shape(original_bytes, sample, {"dlig": True})
    after = shape(result.font_bytes, sample, {"dlig": True})
    assert after == before
    for (gid, _), _ in zip(after, before):
        assert outline_by_gid(out, gid) == outline_by_gid(original, gid)


def test_original_kerning_still_works_but_copies_have_none(main):
    original_bytes, result, _ = main
    [(_, a_adv), _] = shape(original_bytes, "af")
    [(_, a_kerned), _] = shape(result.font_bytes, "af")
    assert a_kerned == a_adv  # kerning in original font is applied on 'a'
    plain_a_adv = TTFont(BytesIO(original_bytes))["hmtx"]["a"][0]
    assert a_adv == plain_a_adv + KERN_A_F
    pair = chr(result.mapping["a"][0]) + chr(result.mapping["f"][0])
    [(_, copy_adv), _] = shape(result.font_bytes, pair)
    assert copy_adv == plain_a_adv


def test_output_font_is_renamed(main):
    _, result, out = main
    name = out["name"]
    assert NAME_SUFFIX == " HT"
    assert name.getDebugName(1) == "Testfont HT"
    assert name.getDebugName(4) == "Testfont Regular HT"
    assert name.getDebugName(6) == "TestfontHT-Regular"
    assert (result.original_name, result.output_name) == ("Testfont", "Testfont HT")


def test_output_passes_fonttools_and_ots(main, tmp_path):
    _, result, _ = main
    TTFont(BytesIO(result.font_bytes)).ensureDecompiled()
    path = tmp_path / "out.ttf"
    path.write_bytes(result.font_bytes)
    check = ots.sanitize(str(path), str(tmp_path / "clean.ttf"), capture_output=True)
    assert check.returncode == 0, check.stderr


def test_mapping_covers_every_unit(main):
    original_bytes, result, _ = main
    units = find_text_units(TTFont(BytesIO(original_bytes)))
    assert set(result.mapping) == {u.text for u in units}
    assert all(len(cps) == 20 for cps in result.mapping.values())


def test_large_font_uses_supplementary_pua_and_still_works(tmp_path):
    """330 characters x 20 = 6600 copies: more than the 6400 BMP PUA slots."""
    original_bytes = to_bytes(build_plain_font(330))
    result = build_font(original_bytes)
    cps = [cp for cps in result.mapping.values() for cp in cps]
    supp = [cp for cp in cps if cp in SUPPLEMENTARY_PUA_A]
    assert len(supp) == 200
    assert sum(cp in BMP_PUA for cp in cps) == 6400
    out = TTFont(BytesIO(result.font_bytes))
    cmap = out.getBestCmap()
    for text, codepoints in result.mapping.items():
        for cp in codepoints:
            [(gid, _)] = shape(result.font_bytes, chr(cp))
            assert out.getGlyphName(gid) == cmap[cp]
    path = tmp_path / "out.ttf"
    path.write_bytes(result.font_bytes)
    assert ots.sanitize(str(path), str(tmp_path / "c.ttf"), capture_output=True).returncode == 0


def test_two_builds_differ():
    original_bytes = to_bytes(build_main_font())
    assert build_font(original_bytes).mapping != build_font(original_bytes).mapping


def test_glyphs_keep_position_when_stored_box_is_off():
    """Some real fonts store a glyph box that is off by a unit; renderers
    position glyphs by the stored box, so neither the original nor its copies
    may move. (Found with DejaVu Sans Mono Oblique.)"""
    from tests.fonts import build_stale_bbox_font

    original_bytes = to_bytes_no_recalc(build_stale_bbox_font())
    original = TTFont(BytesIO(original_bytes))
    assert original["glyf"]["a"].xMin == 49  # real leftmost point is at 50
    result = build_font(original_bytes)
    out = TTFont(BytesIO(result.font_bytes))
    cmap = out.getBestCmap()
    for glyph, text in [("a", "a"), ("f", "f")]:
        gid = original.getGlyphID(glyph)
        expected = outline_by_gid(original, gid)
        assert outline_by_gid(out, gid) == expected
        for cp in result.mapping[text]:
            assert outline_by_gid(out, out.getGlyphID(cmap[cp])) == expected


def to_bytes_no_recalc(font):
    font.recalcBBoxes = False
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()
