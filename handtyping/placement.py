"""Choose random Private Use Area code points for glyph copies.

The Basic Multilingual Plane PUA (U+E000–U+F8FF) is used first. Only when
every free code point there is taken do copies go into Supplementary Private
Use Area-A (U+F0000–U+FFFFD).
"""

import random

from handtyping.copies import COPIES_PER_UNIT
from handtyping.errors import FontRejected

BMP_PUA = range(0xE000, 0xF8FF + 1)
SUPPLEMENTARY_PUA_A = range(0xF0000, 0xFFFFD + 1)
MAX_GLYPHS = 65535


def check_capacity(
    num_glyphs: int,
    num_units: int,
    used_codepoints: set[int],
    copies_per_unit: int = COPIES_PER_UNIT,
) -> None:
    """Raise FontRejected if the copies won't fit in the font or the PUA."""
    needed = num_units * copies_per_unit
    total = num_glyphs + needed
    if total > MAX_GLYPHS:
        raise FontRejected(
            f"This font is too large. It has {num_glyphs:,} glyphs and needs "
            f"{needed:,} copies ({copies_per_unit} for each of {num_units:,} "
            f"characters and ligatures), {total:,} glyphs in total. "
            f"A TrueType font can hold at most {MAX_GLYPHS:,} glyphs."
        )
    free = _free(BMP_PUA, used_codepoints) + _free(SUPPLEMENTARY_PUA_A, used_codepoints)
    if needed > len(free):
        raise FontRejected(
            f"This font needs {needed:,} Private Use Area code points for its copies, "
            f"but only {len(free):,} are free."
        )


def assign_codepoints(
    glyph_names: list[str],
    used_codepoints: set[int],
    rng: random.Random | None = None,
) -> dict[str, int]:
    """Give each glyph its own random, unused PUA code point."""
    rng = rng or random.SystemRandom()
    count = len(glyph_names)
    free_bmp = _free(BMP_PUA, used_codepoints)
    if count <= len(free_bmp):
        chosen = rng.sample(free_bmp, count)
    else:
        free_supp = _free(SUPPLEMENTARY_PUA_A, used_codepoints)
        chosen = free_bmp + rng.sample(free_supp, count - len(free_bmp))
        rng.shuffle(chosen)
    return dict(zip(glyph_names, chosen))


def _free(block: range, used: set[int]) -> list[int]:
    return [cp for cp in block if cp not in used]
