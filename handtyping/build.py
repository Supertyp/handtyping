"""Turn an uploaded TrueType font into the PUA-encoded output font."""

import random
from dataclasses import dataclass
from io import BytesIO

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

from handtyping.analysis import find_text_units
from handtyping.copies import make_copies
from handtyping.errors import FontRejected
from handtyping.placement import assign_codepoints, check_capacity

NAME_SUFFIX = " HT"
_PS_SUFFIX = "HT"
_PS_MAX_LENGTH = 63

# name IDs: 1 family, 3 unique ID, 4 full name, 6 PostScript name,
# 16 typographic family, 21 WWS family
_APPEND_SUFFIX_IDS = (1, 3, 4, 16, 21)
_POSTSCRIPT_ID = 6


@dataclass
class BuildResult:
    font_bytes: bytes
    mapping: dict[str, list[int]]  # text -> its PUA code points
    original_name: str
    output_name: str
    postscript_name: str  # of the output font; used for file names


def load_font(font_bytes: bytes) -> TTFont:
    """Open an uploaded file, or raise FontRejected saying why it can't be used."""
    if font_bytes[:4] == b"ttcf":
        raise FontRejected(
            "This file is a font collection (.ttc). Please upload a single TrueType font (.ttf)."
        )
    try:
        font = TTFont(BytesIO(font_bytes))
        font.ensureDecompiled()
    except Exception:
        raise FontRejected("This file is not a valid TrueType font (.ttf).") from None
    if font.flavor is not None:
        raise FontRejected(
            "This file is a web font (WOFF/WOFF2). Please upload a TrueType font (.ttf)."
        )
    if "CFF " in font or "CFF2" in font:
        raise FontRejected(
            "This font has PostScript (CFF) outlines, as most .otf files do. "
            "Only TrueType fonts (.ttf) are supported."
        )
    if "glyf" not in font or "cmap" not in font:
        raise FontRejected("This file is not a valid TrueType font (.ttf).")
    if "fvar" in font:
        raise FontRejected("Variable fonts are not supported. Please upload a static TrueType font.")
    return font


def build_font(font_bytes: bytes, rng: random.Random | None = None) -> BuildResult:
    rng = rng or random.SystemRandom()
    font = load_font(font_bytes)

    units = find_text_units(font)
    if not units:
        raise FontRejected("This font contains no characters, so there is nothing to copy.")
    used = _used_codepoints(font)
    check_capacity(len(font.getGlyphOrder()), len(units), used)

    copies = make_copies(font, units, rng=rng)
    all_copies = [name for names in copies.values() for name in names]
    placed = assign_codepoints(all_copies, used, rng)
    _add_to_cmap(font, {cp: name for name, cp in placed.items()})
    if "OS/2" in font:
        font["OS/2"].recalcUnicodeRanges(font)

    original_name = font["name"].getBestFamilyName()
    _rename(font)

    # Keep every original glyph's stored bounding box exactly as it was:
    # renderers position glyphs by it, and some fonts store boxes that don't
    # match the outline exactly. Font-wide totals are recalculated here.
    font.recalcBBoxes = False
    font["maxp"].recalc(font)
    font["hhea"].recalc(font)

    out = BytesIO()
    font.save(out)
    return BuildResult(
        font_bytes=out.getvalue(),
        mapping={text: [placed[n] for n in names] for text, names in copies.items()},
        original_name=original_name,
        output_name=font["name"].getBestFamilyName(),
        postscript_name=font["name"].getDebugName(_POSTSCRIPT_ID) or "",
    )


def _used_codepoints(font: TTFont) -> set[int]:
    used: set[int] = set()
    for table in font["cmap"].tables:
        if table.isUnicode():
            used.update(table.cmap)
    return used


def _add_to_cmap(font: TTFont, additions: dict[int, str]) -> None:
    """Rebuild the Unicode character maps with `additions` included.

    Format 4 holds the Basic Multilingual Plane; format 12 is added when any
    code point lies beyond it. Other subtables (e.g. variation sequences,
    legacy Mac) are kept as they are.
    """
    cmap = font["cmap"]
    full = dict(font.getBestCmap() or {})
    full.update(additions)
    bmp = {cp: g for cp, g in full.items() if cp <= 0xFFFF}

    kept = [t for t in cmap.tables if not t.isUnicode() or t.format == 14]
    new = [_subtable(4, 0, 3, bmp), _subtable(4, 3, 1, bmp)]
    if len(bmp) < len(full):
        new += [_subtable(12, 0, 4, full), _subtable(12, 3, 10, full)]
    cmap.tables = sorted(kept + new, key=lambda t: (t.platformID, t.platEncID, t.format))


def _subtable(fmt: int, platform: int, encoding: int, mapping: dict[int, str]):
    table = CmapSubtable.newSubtable(fmt)
    table.platformID, table.platEncID, table.language = platform, encoding, 0
    table.cmap = dict(mapping)
    return table


def _rename(font: TTFont) -> None:
    for record in font["name"].names:
        try:
            text = record.toUnicode()
        except UnicodeDecodeError:
            continue
        if record.nameID in _APPEND_SUFFIX_IDS:
            record.string = text + NAME_SUFFIX
        elif record.nameID == _POSTSCRIPT_ID:
            record.string = _postscript_name(text)


def _postscript_name(name: str) -> str:
    family, sep, style = name.partition("-")
    room = _PS_MAX_LENGTH - len(_PS_SUFFIX) - len(sep) - len(style)
    return family[: max(room, 1)] + _PS_SUFFIX + sep + style
