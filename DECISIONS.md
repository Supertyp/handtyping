# Decisions

Implementation decisions that matter: ones that would break a test if changed, surprise a user, or constrain future work. Entries are numbered and appended, never rewritten. Each one is flagged to the project owner to decide whether it belongs in SPEC.md.

<!-- Template:
## N. Title
- **Context:**
- **Decision:**
- **Consequences:**
-->

## 1. One text unit per character, even when characters share a glyph
- **Context:** Fonts often map several characters to one glyph (e.g. space and no-break space). SPEC AC-3 requires 20 code points per character, and AC-6 forbids two mapped code points sharing a glyph.
- **Decision:** Each character is its own text unit and gets its own 20 copies, even if it shares a glyph with another character. Characters mapped to `.notdef` are skipped.
- **Consequences:** Fonts with many shared glyphs use more PUA space and glyph slots. The encoder (Part 2) can tell space from no-break space in encoded text.

## 2. How ligatures are found and what text they stand for
- **Context:** SPEC item 3 / AC-4: copy every ligature that stands for a sequence of characters, including discretionary ligatures.
- **Decision:** Ligatures are read from every ligature lookup in the font's GSUB table, whichever feature uses it (liga, dlig, etc., and lookups only reached through other lookups). A ligature's text is the characters of its component glyphs. A ligature is skipped if any component stands for no character. If a component is shared by several characters, the ligature gets one unit for each combination. If two ligatures stand for the same text, the first lookup in the font wins, as it would when the font is used.
- **Consequences:** A few ligatures that the font only applies in special contexts are included too. Their copies are harmless but use PUA space. A ligature glyph that also has its own character (e.g. U+FB01 "ﬁ" mapped to the same glyph as "fi") gets two units, one for each text.

## 3. How copies hide their origin
- **Context:** SPEC item 6 / AC-7: copies must not reveal their original. Glyph names are one leak, but glyph IDs are another: if the 20 copies of "a" sat next to each other, a scraper could group them by ID.
- **Decision:** Copy names are `_` followed by 12 random digits (regenerated if one ever contains the original's name). Copies are added after all original glyphs in one shuffled order, so the IDs of one original's copies are scattered. All randomness comes from the operating system's secure random source.
- **Consequences:** Neither names nor glyph IDs reveal which copies belong together. Identical outlines still do; changing that is a spec non-goal. Original glyph IDs are unchanged, so the font's existing tables stay valid.

## 4. Copies have no hinting, and two optional tables are dropped
- **Context:** TrueType glyphs can carry hinting instructions that improve rendering at small sizes, mainly on Windows. Copies are rebuilt from the outline, which drops them. The optional `hdmx` and `LTSH` tables hold one entry per glyph and would no longer match the glyph count.
- **Decision:** Copies get no hinting instructions. `hdmx` and `LTSH` are removed from the output font if present. Original glyphs keep their hinting.
- **Consequences:** At small sizes on Windows, encoded text may render slightly differently from the same text in original characters: a little blurrier or less crisp. Renderers recompute what the dropped tables held, so removing them has no visible effect.
