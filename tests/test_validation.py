"""Rejecting invalid and unsupported fonts (spec items 17-18, AC-14, AC-15)."""

import pytest

from handtyping.build import build_font, load_font
from handtyping.errors import FontRejected
from tests import fonts


def rejection(data: bytes) -> str:
    with pytest.raises(FontRejected) as exc:
        build_font(data)
    return exc.value.message


def test_valid_truetype_loads():
    assert "glyf" in load_font(fonts.to_bytes(fonts.build_main_font()))


@pytest.mark.parametrize("data", [b"", b"hello, not a font", b"\x00\x01\x00\x00garbage"])
def test_not_a_font(data):
    assert "not a valid TrueType font" in rejection(data)


def test_truncated_font():
    data = fonts.to_bytes(fonts.build_main_font())
    assert "not a valid TrueType font" in rejection(data[: len(data) // 2])


def test_cff_opentype_rejected():
    assert "CFF" in rejection(fonts.build_otf_bytes())


def test_woff_rejected():
    assert "WOFF" in rejection(fonts.build_woff_bytes())


def test_collection_rejected():
    assert "collection" in rejection(fonts.build_ttc_bytes())


def test_variable_font_rejected():
    assert "Variable fonts" in rejection(fonts.build_variable_bytes())


def test_font_without_characters_rejected():
    assert "no characters" in rejection(fonts.build_empty_cmap_bytes())


def test_oversized_font_rejected():
    data = fonts.to_bytes(fonts.build_plain_font(3300))
    assert "too large" in rejection(data)
