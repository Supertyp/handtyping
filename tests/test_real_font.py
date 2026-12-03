"""Step 8: end-to-end checks on a real font (AC-3 to AC-17).

DejaVu Sans Mono Oblique (Bitstream Vera licence, see tests/data/DejaVu-LICENSE.txt):
2,685 text units -> 53,700 copies, so it fills the BMP PUA and goes deep
into Supplementary PUA-A.
"""

import json
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import ots
import pytest
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from handtyping.analysis import find_text_units
from handtyping.build import build_font
from handtyping.errors import FontRejected
from handtyping.mapping import mapping_json
from handtyping.placement import BMP_PUA, SUPPLEMENTARY_PUA_A

DATA = Path(__file__).parent / "data"
FONT = DATA / "DejaVuSansMono-Oblique.ttf"


@pytest.fixture(scope="module")
def real():
    original_bytes = FONT.read_bytes()
    result = build_font(original_bytes)
    original = TTFont(BytesIO(original_bytes))
    out = TTFont(BytesIO(result.font_bytes))
    return original_bytes, original, result, out


def shaper(font_bytes):
    hb_font = hb.Font(hb.Face(font_bytes))

    def shape(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hb_font, buf, {})
        return [(i.codepoint, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    return shape


def outline(font, glyph_name):
    glyph_set = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(pen)
    return pen.value


def test_every_character_and_ligature_has_twenty_codepoints(real):
    """AC-3, AC-4, AC-12."""
    _, original, result, _ = real
    units = find_text_units(original)
    assert set(result.mapping) == {u.text for u in units}
    for cp in original.getBestCmap():
        assert len(result.mapping[chr(cp)]) == 20
    for text in ["fi", "fl", "ä", "ö", "ü", "Ä", "Ö", "Ü", "ß", "é"]:
        assert len(result.mapping[text]) == 20


def has_scaled_or_rotated_part(glyf, glyph_name):
    glyph = glyf[glyph_name]
    if not glyph.isComposite():
        return False
    return any(
        hasattr(c, "transform") or has_scaled_or_rotated_part(glyf, c.glyphName)
        for c in glyph.components
    )


def assert_same_outline(copy, original, allow_rounding):
    """Identical, or (if allowed) every point within less than one font unit."""
    if not allow_rounding:
        assert copy == original
        return
    assert [op for op, _ in copy] == [op for op, _ in original]
    for (_, copy_pts), (_, orig_pts) in zip(copy, original):
        for c, o in zip(copy_pts, orig_pts):
            assert (c is None) == (o is None)
            if c is not None:
                assert abs(c[0] - o[0]) < 1 and abs(c[1] - o[1]) < 1


def test_every_codepoint_draws_a_distinct_flat_copy_of_its_original(real):
    """AC-5, AC-6, AC-7: checked for every one of the 53,700 copies."""
    _, original, result, out = real
    shape = shaper(result.font_bytes)
    units = {u.text: u.glyph for u in find_text_units(original)}
    seen_gids = set()
    assert has_scaled_or_rotated_part(original["glyf"], "dcaron")  # the rounding case is exercised
    outline_cache = {}
    for text, codepoints in result.mapping.items():
        source = units[text]
        if source not in outline_cache:
            outline_cache[source] = outline(original, source)
        for cp in codepoints:
            [(gid, adv)] = shape(chr(cp))
            name = out.getGlyphName(gid)
            assert gid not in seen_gids and gid >= len(original.getGlyphOrder())
            seen_gids.add(gid)
            assert adv == original["hmtx"][source][0]
            assert not out["glyf"][name].isComposite()
            assert source not in name
            assert_same_outline(
                outline(out, name),
                outline_cache[source],
                allow_rounding=has_scaled_or_rotated_part(original["glyf"], source),
            )


def test_codepoints_fill_bmp_pua_then_supplementary(real):
    """AC-8, AC-9."""
    _, original, result, _ = real
    cps = [cp for cps in result.mapping.values() for cp in cps]
    assert len(cps) == len(set(cps)) == 53_700
    used_before = set(original.getBestCmap())
    assert used_before.isdisjoint(cps)
    assert set(BMP_PUA) - used_before <= set(cps)
    assert all(cp in BMP_PUA or cp in SUPPLEMENTARY_PUA_A for cp in cps)


def test_original_text_renders_unchanged(real):
    """AC-10."""
    original_bytes, original, result, out = real
    sample = "Grüße aus Köln: fi fl Ärger, Öl, Übel, café — 0123456789!"
    before = shaper(original_bytes)(sample)
    after = shaper(result.font_bytes)(sample)
    assert after == before
    for gid, _ in after:
        name = original.getGlyphName(gid)
        assert outline(out, name) == outline(original, name)


def test_output_is_valid_and_renamed(real, tmp_path):
    """AC-16, AC-17."""
    _, original, result, out = real
    path = tmp_path / "out.ttf"
    path.write_bytes(result.font_bytes)
    check = ots.sanitize(str(path), str(tmp_path / "clean.ttf"), capture_output=True)
    assert check.returncode == 0, check.stderr
    for name_id in (1, 4):
        assert out["name"].getDebugName(name_id) == original["name"].getDebugName(name_id) + " HT"


def test_mapping_file_round_trips(real):
    _, _, result, _ = real
    doc = json.loads(mapping_json(result, "x", datetime.now(timezone.utc)))
    assert len(doc["units"]) == len(result.mapping)


def test_two_runs_differ(real):
    """AC-11."""
    original_bytes, _, result, _ = real
    assert build_font(original_bytes).mapping != result.mapping


def test_too_large_real_font_is_rejected():
    """AC-15: DejaVu Sans (about 6,000 characters) can't fit 20 copies of each."""
    system_font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if not system_font.exists():
        pytest.skip("DejaVu Sans not installed")
    with pytest.raises(FontRejected, match="too large"):
        build_font(system_font.read_bytes())
