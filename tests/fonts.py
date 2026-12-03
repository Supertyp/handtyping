"""Builders for small, fully known TrueType test fonts.

Every glyph gets a distinct outline (a rectangle whose size depends on its
index) so that tests can tell glyphs apart by shape.
"""

from io import BytesIO

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

FAMILY = "Testfont"
UPM = 1000


def _rect(width: int, height: int, x: int = 50, y: int = 0) -> Glyph:
    pen = TTGlyphPen(None)
    pen.moveTo((x, y))
    pen.lineTo((x, y + height))
    pen.lineTo((x + width, y + height))
    pen.lineTo((x + width, y))
    pen.closePath()
    return pen.glyph()


def _empty() -> Glyph:
    return TTGlyphPen(None).glyph()


def _composite(*parts: tuple[str, int, int]) -> Glyph:
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = []
    for name, dx, dy in parts:
        comp = GlyphComponent()
        comp.glyphName = name
        comp.x, comp.y = dx, dy
        comp.flags = 0
        glyph.components.append(comp)
    return glyph


# Characters in the main test font: code point -> glyph name.
MAIN_CMAP = {
    0x0020: "space",
    0x00A0: "space",          # no-break space shares the space glyph
    0x0061: "a",
    0x0066: "f",
    0x0069: "i",
    0x006C: "l",
    0x0308: "dieresiscomb",
    0x00E4: "adieresis",      # composite: a + dieresiscomb
    0x00DF: "germandbls",
    0xE000: "uniE000",        # code point already in the PUA
}

# Ligatures in the main test font: glyph name -> text it stands for.
MAIN_LIGATURES = {
    "f_i": "fi",
    "f_l": "fl",
    "f_f_i": "ffi",
    "l_l": "ll",              # discretionary ligature (dlig)
}

# Glyphs that stand for no text.
MAIN_NON_TEXT = {".notdef", "a.alt", "a.alt_f"}

MAIN_FEATURES = """
languagesystem DFLT dflt;
languagesystem latn dflt;

feature liga {
    sub f f i by f_f_i;
    sub f i by f_i;
    sub f l by f_l;
    sub a.alt f by a.alt_f;
} liga;

feature dlig {
    sub l l by l_l;
} dlig;

feature salt {
    sub a by a.alt;
} salt;

feature kern {
    pos a f -50;
} kern;
"""

KERN_A_F = -50


def build_main_font() -> TTFont:
    """A small font with umlauts, composites, ligatures and edge cases."""
    order = [
        ".notdef", "space", "a", "f", "i", "l", "dieresiscomb", "adieresis",
        "germandbls", "uniE000", "f_i", "f_l", "f_f_i", "l_l", "a.alt", "a.alt_f",
    ]
    glyphs = {}
    for idx, name in enumerate(order):
        glyphs[name] = _rect(100 + 10 * idx, 200 + 20 * idx)
    glyphs["space"] = _empty()
    glyphs["adieresis"] = _composite(("a", 0, 0), ("dieresiscomb", 30, 500))
    metrics = {name: (600 + 5 * idx, 50) for idx, name in enumerate(order)}
    metrics["space"] = (250, 0)
    return _build(order, glyphs, metrics, MAIN_CMAP, MAIN_FEATURES)


def build_plain_font(num_chars: int, first_codepoint: int = 0x4E00) -> TTFont:
    """A font with `num_chars` mapped characters and nothing else."""
    order = [".notdef"] + [f"g{i}" for i in range(num_chars)]
    glyphs = {name: _rect(100 + i % 50, 200 + i % 70) for i, name in enumerate(order)}
    metrics = {name: (600, 50) for name in order}
    cmap = {first_codepoint + i: f"g{i}" for i in range(num_chars)}
    return _build(order, glyphs, metrics, cmap, None)


def _build(order, glyphs, metrics, cmap, features) -> TTFont:
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({
        "familyName": FAMILY,
        "styleName": "Regular",
        "fullName": f"{FAMILY} Regular",
        "psName": f"{FAMILY}-Regular",
        "uniqueFontIdentifier": f"{FAMILY}-Regular-1.0",
    })
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    fb.setupPost()
    if features:
        fb.addOpenTypeFeatures(features)
    return reload(fb.font)


def reload(font: TTFont) -> TTFont:
    """Round-trip through bytes, as a real uploaded file would be."""
    buf = BytesIO()
    font.save(buf)
    buf.seek(0)
    return TTFont(buf)


def to_bytes(font: TTFont) -> bytes:
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


# --- Unsupported inputs ---------------------------------------------------

def build_otf_bytes() -> bytes:
    """An OpenType font with CFF outlines (not TrueType)."""
    from fontTools.pens.t2CharStringPen import T2CharStringPen

    fb = FontBuilder(UPM, isTTF=False)
    order = [".notdef", "a"]
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x61: "a"})
    charstrings = {}
    for name in order:
        pen = T2CharStringPen(600, None)
        pen.moveTo((50, 0)); pen.lineTo((50, 500)); pen.lineTo((400, 500)); pen.closePath()
        charstrings[name] = pen.getCharString()
    fb.setupCFF("Testfont-Regular", {"FullName": "Testfont Regular"}, charstrings, {})
    fb.setupHorizontalMetrics({n: (600, 50) for n in order})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": FAMILY, "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    return to_bytes(fb.font)


def build_woff_bytes() -> bytes:
    font = build_main_font()
    font.flavor = "woff"
    return to_bytes(font)


def build_ttc_bytes() -> bytes:
    from fontTools.ttLib import TTCollection

    collection = TTCollection()
    collection.fonts = [build_main_font(), build_main_font()]
    buf = BytesIO()
    collection.save(buf)
    return buf.getvalue()


def build_variable_bytes() -> bytes:
    font = build_main_font()
    fb = FontBuilder(font=font)
    fb.setupFvar([("wght", 100, 400, 900, "Weight")], [])
    return to_bytes(fb.font)


def build_empty_cmap_bytes() -> bytes:
    """A valid TrueType font that maps no characters at all."""
    return to_bytes(build_plain_font(0))


def build_stale_bbox_font() -> TTFont:
    """Main font, but glyph 'a' stores a bounding box 1 unit left of its real one,
    and glyph 'f' has a side bearing that doesn't match its stored box.

    Real fonts do this (e.g. DejaVu Sans Mono Oblique). Renderers position the
    glyph using the stored box, so copies must keep the same relationship.
    """
    font = build_main_font()
    font["glyf"]["a"].xMin -= 1
    advance, _ = font["hmtx"]["a"]
    font["hmtx"]["a"] = (advance, font["glyf"]["a"].xMin)
    # 'f': side bearing differs from the stored box edge, which shifts the
    # glyph when drawn. Also seen in DejaVu Sans Mono Oblique.
    advance, lsb = font["hmtx"]["f"]
    font["hmtx"]["f"] = (advance, lsb + 7)
    font.recalcBBoxes = False
    buf = BytesIO()
    font.save(buf)
    buf.seek(0)
    return TTFont(buf)
