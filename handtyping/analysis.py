"""Find the text units of a font: what each copyable glyph stands for.

A text unit is a piece of text (one character, or the character sequence a
ligature replaces) together with the glyph that displays it. Glyphs that
stand for no text (e.g. .notdef, stylistic alternates) produce no unit.
"""

from dataclasses import dataclass
from itertools import product

from fontTools.ttLib import TTFont

LIGATURE_LOOKUP = 4
EXTENSION_LOOKUP = 7


@dataclass(frozen=True)
class TextUnit:
    text: str
    glyph: str


def find_text_units(font: TTFont) -> list[TextUnit]:
    """Return one unit per character and per ligature character sequence.

    Characters come first in code point order, then ligatures in text order.
    """
    cmap = font.getBestCmap() or {}
    units: dict[str, TextUnit] = {}

    for codepoint in sorted(cmap):
        glyph = cmap[codepoint]
        if glyph != ".notdef":
            units[chr(codepoint)] = TextUnit(chr(codepoint), glyph)

    chars_of_glyph: dict[str, list[str]] = {}
    for unit in units.values():
        chars_of_glyph.setdefault(unit.glyph, []).append(unit.text)

    ligature_units: dict[str, TextUnit] = {}
    for components, lig_glyph in _ligatures(font):
        choices = [chars_of_glyph.get(g) for g in components]
        if not all(choices):
            continue  # a component stands for no character: no exact text
        for chars in product(*choices):
            text = "".join(chars)
            # The first ligature for a sequence wins, as it would when shaping.
            ligature_units.setdefault(text, TextUnit(text, lig_glyph))

    for text in sorted(ligature_units):
        units[text] = ligature_units[text]
    return list(units.values())


def _ligatures(font: TTFont):
    """Yield (component glyph names, ligature glyph) from every ligature lookup."""
    if "GSUB" not in font:
        return
    lookup_list = font["GSUB"].table.LookupList
    if lookup_list is None:
        return
    for lookup in lookup_list.Lookup:
        for subtable in lookup.SubTable:
            lookup_type = lookup.LookupType
            if lookup_type == EXTENSION_LOOKUP:
                lookup_type = subtable.ExtensionLookupType
                subtable = subtable.ExtSubTable
            if lookup_type != LIGATURE_LOOKUP:
                continue
            for first, ligs in subtable.ligatures.items():
                for lig in ligs:
                    yield [first, *lig.Component], lig.LigGlyph
