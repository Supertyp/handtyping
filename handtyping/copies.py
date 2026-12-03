"""Make real, separate copies of glyphs that don't reveal their original.

Each copy:
- has the same outline and advance width as its original;
- is a plain outline (composites are flattened), so it references no glyph;
- has a random, meaningless name;
- carries no hinting instructions and no kerning.

Copies are added to the end of the glyph order in shuffled order, so glyph
IDs don't group the copies of one original together. Existing glyph IDs are
unchanged, so all existing tables that refer to glyphs stay valid.
"""

import random

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from handtyping.analysis import TextUnit

COPIES_PER_UNIT = 20

# Tables with one entry per glyph that we don't rebuild; dropped if present.
_PER_GLYPH_TABLES_TO_DROP = ("hdmx", "LTSH")

_NAME_DIGITS = 12


def make_copies(
    font: TTFont,
    units: list[TextUnit],
    copies_per_unit: int = COPIES_PER_UNIT,
    rng: random.Random | None = None,
) -> dict[str, list[str]]:
    """Add copies to `font` in place. Return text -> names of its copies."""
    rng = rng or random.SystemRandom()
    glyph_set = font.getGlyphSet()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    vmtx = font["vmtx"] if "vmtx" in font else None

    original_order = list(font.getGlyphOrder())
    taken = set(original_order)
    flat_cache: dict[str, object] = {}
    copies: dict[str, list[str]] = {}
    new_names: list[str] = []

    for unit in units:
        names = []
        for _ in range(copies_per_unit):
            name = _random_name(rng, taken, unit.glyph)
            taken.add(name)
            copy = _flat_glyph(glyph_set, unit.glyph, flat_cache)
            glyf[name] = copy
            hmtx[name], vmetrics = _metrics(glyf, hmtx, vmtx, unit.glyph, copy)
            if vmtx is not None:
                vmtx[name] = vmetrics
            names.append(name)
        copies[unit.text] = names
        new_names.extend(names)

    rng.shuffle(new_names)
    order = original_order + new_names
    font.setGlyphOrder(order)
    glyf.setGlyphOrder(order)

    for tag in _PER_GLYPH_TABLES_TO_DROP:
        if tag in font:
            del font[tag]
    return copies


def _metrics(glyf, hmtx, vmtx, original_name: str, copy):
    """Metrics for `copy` that put it exactly where the original is drawn.

    Horizontally: renderers shift a glyph by (side bearing - stored box
    edge). The copy's outline was drawn from the original with that shift
    already applied, so the copy's side bearing equals its own box edge
    (no further shift).

    Vertically (only if the font has vertical metrics): the copy keeps the
    original's top position, which is (stored top + top bearing).
    """
    advance, lsb = hmtx[original_name]
    vmetrics = vmtx[original_name] if vmtx is not None else None
    if copy.numberOfContours:
        lsb = copy.xMin
        original = glyf[original_name]
        if vmetrics is not None and original.numberOfContours:
            if not hasattr(original, "yMax"):
                original.recalcBounds(glyf)
            v_advance, tsb = vmetrics
            vmetrics = (v_advance, tsb + original.yMax - copy.yMax)
    return (advance, lsb), vmetrics


def _random_name(rng: random.Random, taken: set[str], original: str) -> str:
    while True:
        name = "_" + "".join(rng.choice("0123456789") for _ in range(_NAME_DIGITS))
        if name not in taken and original not in name:
            return name


def _flat_glyph(glyph_set, glyph_name: str, cache: dict):
    """A new plain-outline glyph with the same shape as `glyph_name`."""
    if glyph_name not in cache:
        recording = DecomposingRecordingPen(glyph_set)
        glyph_set[glyph_name].draw(recording)
        cache[glyph_name] = recording
    pen = TTGlyphPen(None)
    cache[glyph_name].replay(pen)
    glyph = pen.glyph()  # a fresh object each time
    if glyph.numberOfContours:
        glyph.recalcBounds(None)
    return glyph
