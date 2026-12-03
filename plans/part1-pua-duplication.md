# Plan: Part 1 — PUA glyph duplication

Branch: `part1-pua-duplication`. Covers all of SPEC.md (AC-1 to AC-17).
Tests are written before code in every step; a step is done when its tests pass.

## Approach

- Python 3.12, managed with `uv`. Libraries: fontTools (font work), Flask (web page + server), pytest.
- For testing only: `uharfbuzz` (real text shaping, to show what a renderer draws) and `opentype-sanitizer` (OTS, the validator browsers use) for AC-16.
- Test fonts are **built in code** with fontTools' FontBuilder, so every case is known and controlled: plain letters, an umlaut built as a composite (a + ¨), ligatures (fi, fl, ffi), an unmapped alternate glyph, a glyph shared by two characters (space / no-break space), a code point already in the PUA, and an oversized font. A real open-licence font is used for one end-to-end smoke test.
- Code layout: `handtyping/` package (font logic, independent of the web), `handtyping/web/` (Flask), `tests/`.

## Steps

| # | Step | Tests that show it is done | ACs |
|---|------|----------------------------|-----|
| 0 | Project setup: `pyproject.toml`, dependencies, pytest runs, test-font builders in `tests/fonts.py`. | pytest runs; fixture fonts load in fontTools. | – |
| 1 | **Find what to copy.** From the font's character map and ligature substitutions, list every text unit (a character, or a ligature's character sequence) with its glyph. Skip glyphs that stand for no text. | Fixture font gives exactly the expected units: letters, ä, fi/fl/ffi, both space and no-break space; alternate glyph absent. | 3, 4, 12 |
| 2 | **Make copies.** 20 new glyphs per text unit: same outline and advance width, composites flattened, random meaningless names, no kerning. | Outlines and widths match the original; none is composite; no name contains the original's name; all glyphs distinct. | 5, 6, 7, 12 |
| 3 | **Place copies.** Random distinct PUA code points, avoiding ones the font already uses, BMP PUA first and then plane 15. Check limits before building. | Code points distinct, in range, never pre-used; plane 15 only once BMP PUA is full; two runs differ; oversized font raises a clear error. | 8, 9, 11, 15 |
| 4 | **Build the output font.** Add copies and code points; keep original characters untouched; rename with suffix; save as TTF. | Every original character draws the same as before; HarfBuzz draws each PUA code point with the expected copy; OTS and fontTools accept the font; names have the suffix. | 5, 10, 16, 17 |
| 5 | **Write the mapping file** (JSON). | Every character and ligature has exactly 20 entries matching the font; JSON is valid and loads back. | 3, 4 |
| 6 | **Store results.** Save font, mapping and metadata (ID, timestamp) under `storage/<id>/`; never the upload; nothing stored on failure. | Files and metadata present after success; original absent; storage empty after each kind of failure. | 13, 14, 15 |
| 7 | **Web page.** Upload form with required rights checkbox (also enforced on the server), result page with two download links, clear error messages. Tested with Flask's test client. | Valid upload returns both downloads; missing checkbox refused; invalid file, `.otf`, variable font and oversized font each give a message. | 1, 2, 14, 15 |
| 8 | **End-to-end smoke test** with a real open-licence TTF, plus `README` with how to run it. | Full run on the real font passes the AC-3 to AC-17 checks. | all |

## Decisions I expect to log in DECISIONS.md (and flag to you)

- The exact name suffix and output file names.
- A glyph shared by two characters (space / no-break space) gets 20 copies *per character*. AC-3 and AC-6 together require this.
- Copies get no TrueType hinting instructions. This keeps them simple, but small sizes may render slightly differently from the original on Windows.
- The JSON layout of the mapping file (sketch below).
- The supplementary PUA needs a newer character-map format (format 12) as well as the usual one. Very old software may ignore the supplementary copies.

Mapping sketch:
```json
{
  "id": "…", "created": "2026-12-03T…Z",
  "font": {"original_name": "Example", "output_name": "Example HT"},
  "copies_per_unit": 20,
  "units": [
    {"text": "ä", "codepoints": ["U+E4A1", "U+F0012", …]},
    {"text": "ffi", "codepoints": […]}
  ]
}
```

## Open questions

1. **Name suffix.** Not answered; defaulting to `" HT"` ("Roboto" → "Roboto HT"). Will be logged as a decision.
2. **Ligatures.** Answered: only ligatures standing for a character sequence. AC-4 wording change proposed; awaiting approval.
3. **Ligature types.** Answered: all ligature features, including discretionary.
