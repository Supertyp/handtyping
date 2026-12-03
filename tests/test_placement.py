"""Step 3: random PUA placement and size limits (AC-8, AC-9, AC-11, AC-15)."""

import pytest

from handtyping.errors import FontRejected
from handtyping.placement import (
    BMP_PUA,
    MAX_GLYPHS,
    SUPPLEMENTARY_PUA_A,
    assign_codepoints,
    check_capacity,
)

BMP_SIZE = len(BMP_PUA)  # 6400


def names(n):
    return [f"_{i:012d}" for i in range(n)]


def in_pua(cp):
    return cp in BMP_PUA or cp in SUPPLEMENTARY_PUA_A


def test_pua_ranges_match_spec():
    assert (BMP_PUA.start, BMP_PUA.stop - 1) == (0xE000, 0xF8FF)
    assert (SUPPLEMENTARY_PUA_A.start, SUPPLEMENTARY_PUA_A.stop - 1) == (0xF0000, 0xFFFFD)


def test_codepoints_distinct_in_range_and_unused():
    used = {0xE000, 0xE001, 0x41}
    placed = assign_codepoints(names(300), used)
    cps = list(placed.values())
    assert sorted(placed) == names(300)
    assert len(set(cps)) == 300
    assert all(in_pua(cp) for cp in cps)
    assert used.isdisjoint(cps)


def test_small_set_stays_in_bmp():
    placed = assign_codepoints(names(BMP_SIZE), set())
    assert all(cp in BMP_PUA for cp in placed.values())


def test_supplementary_only_once_bmp_is_full():
    used = {0xE000 + i for i in range(100)}
    free_bmp = BMP_SIZE - 100
    placed = assign_codepoints(names(free_bmp + 50), used)
    cps = set(placed.values())
    assert set(BMP_PUA) - used <= cps          # every free BMP slot used
    assert sum(cp in SUPPLEMENTARY_PUA_A for cp in cps) == 50


def test_placement_differs_between_runs():
    assert assign_codepoints(names(200), set()) != assign_codepoints(names(200), set())


def test_placement_is_not_sequential():
    placed = assign_codepoints(names(200), set())
    cps = [placed[n] for n in names(200)]
    assert cps != sorted(cps)


def test_capacity_ok_at_glyph_limit():
    # 1 + 20 * 3276 = 65521 glyphs: fits
    check_capacity(num_glyphs=1, num_units=3276, used_codepoints=set())


def test_too_many_glyphs_rejected():
    with pytest.raises(FontRejected) as exc:
        # 1000 + 20 * 3300 = 67000 glyphs: too many
        check_capacity(num_glyphs=1000, num_units=3300, used_codepoints=set())
    assert "65,535" in exc.value.message
    assert MAX_GLYPHS == 65535


def test_pua_exhausted_rejected():
    used = set(BMP_PUA) | set(SUPPLEMENTARY_PUA_A)
    with pytest.raises(FontRejected) as exc:
        check_capacity(num_glyphs=10, num_units=5, used_codepoints=used)
    assert "Private Use Area" in exc.value.message
