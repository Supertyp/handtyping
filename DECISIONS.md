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

## 5. Output font naming
- **Context:** SPEC item 14 / AC-17: the output font is the original's name with a suffix. Several name entries exist (family, full name, PostScript name, unique ID, typographic family).
- **Decision:** The suffix is ` HT`. It is appended to the family, full name, unique ID, typographic family and WWS family, so "Testfont" becomes "Testfont HT" and "Testfont Regular" becomes "Testfont Regular HT". The PostScript name can't contain spaces, so `HT` goes before the style part: "Testfont-Regular" becomes "TestfontHT-Regular", shortened to 63 characters if needed.
- **Consequences:** The output installs alongside the original without clashing. The full name reads "… Regular HT" rather than the more usual "… HT Regular", because the spec says the original's name followed by a suffix.

## 6. How the character map is rebuilt
- **Context:** Copies need entries in the font's character map. The usual format (4) covers only the Basic Multilingual Plane. Copies in Supplementary PUA-A need format 12.
- **Decision:** The Unicode character maps are rebuilt: format 4 for BMP characters always, and format 12 for everything when any copy lies beyond the BMP. Variation-sequence and non-Unicode subtables are kept unchanged. The font's Unicode-range flags are recalculated so they include the PUA.
- **Consequences:** Software that only reads format 4 (very old software) can't display copies in the supplementary plane. All modern browsers and operating systems read format 12.

## 7. Copies of combining marks don't combine
- **Context:** Fonts map combining marks (e.g. U+0308 combining diaeresis) like any other character, so they are text units and get copies. A renderer places a real combining mark on the preceding letter. A PUA copy is an ordinary character to the renderer, so it is drawn on its own with the glyph's own width, and the font's mark-positioning rules don't apply to it (as with kerning, SPEC item 7).
- **Decision:** Combining marks are copied like any other character. Nothing special is done.
- **Consequences:** For Part 2: text such as "a" + U+0308 encoded character by character would display wrongly. The encoder should first convert text to precomposed form (Unicode NFC, so "ä" is one character) and use the precomposed character's copies. Combinations with no precomposed character can't be encoded faithfully.

## 8. Mapping file layout
- **Context:** SPEC item 13: the mapping is JSON, readable by Part 2 and by a person. Part 2 will depend on its exact layout.
- **Decision:** One UTF-8 JSON object with `format_version` (1), `id`, `created` (UTC, ISO 8601), `font` (`original_name`, `output_name`), `copies_per_unit` (20) and `units`: a list of `{"text": …, "codepoints": ["U+E4A1", …]}`. Characters come first in code point order, then ligatures in text order. Code points use the usual `U+` notation with upper-case hex: four digits in the BMP, five in the supplementary plane. Text is written as real characters ("ä"), not escapes.
- **Consequences:** Part 2 reads this layout. Changing it later means raising `format_version` and handling both versions. Characters that are invisible or unusual (e.g. no-break space, existing PUA characters) appear as themselves in the file, so they are hard to tell apart by eye.

## 9. How results are stored
- **Context:** SPEC items 15-16 / AC-13: keep every generated font and mapping with an ID and timestamp, indefinitely and unencrypted. The original upload is not kept.
- **Decision:** Each result gets a random 32-character hex ID and its own folder, `storage/<id>/`, containing the font, the mapping and a `metadata.json` (ID, UTC creation time, file names, original and output font names). A result is written to a temporary folder and renamed into place only when complete. Files are named after the output font's PostScript name, e.g. `TestfontHT-Regular.ttf` and `TestfontHT-Regular.mapping.json`; the same names are used for downloads. The storage folder is `storage/` in the project and is excluded from git.
- **Consequences:** A failed or interrupted run never leaves a partial result. Results can be found by ID or by searching the metadata files. Nothing is ever deleted automatically, so storage grows without limit.

## 10. Exactly what is rejected
- **Context:** SPEC items 17-18 and the non-goals reject invalid and unsupported files. Some cases aren't spelled out.
- **Decision:** Rejected, each with its own message: files that aren't fonts or are damaged; font collections (.ttc); web fonts (WOFF/WOFF2), even though they could be unpacked; fonts with CFF outlines (most .otf files); variable fonts; fonts that map no characters at all; fonts too large for 20 copies of everything. A font is identified by its contents, not its file extension, so a TrueType font named `.otf` is accepted.
- **Consequences:** Users with a WOFF font must convert it first. The checks read the whole font up front, so damaged fonts fail with a clear message instead of an error part-way through.

## 11. Downloads only work in the uploading browser session
- **Context:** SPEC item 16 says users have no page to browse or re-download past results, but the result page needs download links. A link that worked for anyone with the ID would be a re-download route.
- **Decision:** After a successful upload, the result's ID is remembered in that browser's session cookie (the last 20 per session). Download links work only for IDs in the session; any other request gets "not found". The session key is generated fresh at every server start, so links stop working when the server restarts or the browser session ends. The server listens only on this machine (127.0.0.1, port 5000). Uploads larger than 50 MB are refused.
- **Consequences:** A user who loses their downloads must upload the font again (getting a new random layout). The operator can still find every result in `storage/`. Sharing a download link with someone else doesn't work. To reach the server from other machines on the network, the listening address must be changed.

## 12. Glyph positions are kept exactly, even where a font's stored data is slightly off
- **Context:** Renderers position a TrueType glyph using its stored bounding box together with its left side bearing. Real fonts (e.g. DejaVu Sans Mono Oblique) sometimes store a box that doesn't match the outline, or a side bearing that doesn't equal the box edge. By default fontTools recalculates every box when saving. That moved 328 original glyphs and their copies by a font unit, breaking AC-5 and AC-10 without any visible error.
- **Decision:** Stored glyph boxes of original glyphs are never recalculated; font-wide totals (head, maxp, hhea) are recalculated explicitly instead. A copy's outline is taken from the original exactly as a renderer draws it, so its side bearing is set equal to its own box edge. If the font has vertical metrics, a copy keeps the original's top position.
- **Consequences:** Originals render exactly as before, and copies render exactly where their originals do, even in fonts with inconsistent stored data. The output font keeps any such inconsistencies in the original glyphs rather than "fixing" them.

## 13. How the writing page finds its font and mapping
- **Context:** SPEC Part 2 items 2 and 15: the writing page uses the font and mapping in `test_font/`, and says so clearly if they are missing or unreadable.
- **Decision:** The folder must contain exactly one `.ttf` and one `.mapping.json`; any other count gives a message saying what's wrong. The font is checked only for a TrueType file signature (fully parsing a 7 MB font on every page load would be slow); the mapping must be valid JSON with a `units` list. The folder is checked on every request, so files can be added or swapped without restarting the server. It can be changed with the `HANDTYPING_WRITE_DIR` environment variable. The font maker moved from `/` to `/maker`; `/` is the landing page.
- **Consequences:** Swapping in a different font means replacing both files. A font file that has the right signature but is damaged inside isn't caught by the server; the browser would fail to load it and show text in a fallback font.

## 14. Browser tests and the Chromium libraries
- **Context:** The writing page is tested in a real headless Chromium (Playwright). Chromium needs the NSS libraries, which aren't installed on the development machine, and installing them system-wide needs `sudo`, which isn't available.
- **Decision:** `scripts/fetch-browser-libs.sh` downloads the Ubuntu packages and unpacks them into `~/.cache/handtyping-browser-libs`, without installing anything; the test setup adds that folder to the library path when it exists. Browser tests fail (rather than skip) when Chromium can't start, so missing coverage is never silent.
- **Consequences:** A new machine needs `uv run playwright install chromium` and either the script or `sudo apt-get install libnss3 libnspr4` before the full test suite passes.

## 15. What counts as a keystroke for timing
- **Context:** SPEC Part 2 item 3: the version comes from the time since the previous key that typed or deleted text; cursor movement doesn't count. Paste, drag-and-drop, cut and Enter aren't spelled out.
- **Decision:** Every action that changes the text counts and restarts the timer: typing, Enter, any kind of delete (including cut), paste and drag-and-drop. Drag-and-drop is treated exactly like paste. Moving the cursor, selecting and clicking don't count. The text area stays disabled until the mapping and font have loaded, so no keystroke is lost or encoded wrongly.
- **Consequences:** The letter typed right after a paste is timed from the paste. Text dragged in from elsewhere becomes version 1, and encoded text dragged within the page keeps its versions.

## 16. How the graph is drawn
- **Context:** SPEC Part 2 items 12-14 describe what the graph shows but not its exact geometry. Long texts would squeeze points together.
- **Decision:** Each point sits in the middle of its 50 ms band (version 1 at 0.025 s, version 20 at 0.975 s). 21 faint lines mark the band edges, with the 0 s, 0.5 s and 1 s lines emphasised and labelled. Points are 10 px apart whatever the text length; when they no longer fit, the graph becomes wider, scrolls sideways and jumps to the newest point after every change. The graph is plain SVG redrawn from the text on every change.
- **Consequences:** The whole signature is always available by scrolling, at a constant resolution. Very long texts (tens of thousands of letters) would make redrawing slower; not a concern at prototype scale.

## 17. Word details for the tiles
- **Context:** SPEC Part 2 items 16-21 define words and tiles; some details are open.
- **Decision:** "Letter" means any Unicode letter. Both ' and ’ count as apostrophes. An apostrophe at the very end of the text keeps the word before it unfinished, because a letter may still follow ("don'" becomes "don't"). Lower case uses the browser's standard, language-independent lower-casing. If occurrences of one word differ in length (only possible with rare capitals that lower-case to two characters), each position is averaged over the occurrences that have it. Tiles are at least 160 px wide, 5 px per band, and show at most the first 24 characters of a word. The curves use the same relative scale as the main graph, and thin curves are semi-transparent so overlaps show as darker lines.
- **Consequences:** Tiles for words like "don't" don't flicker while typing. A word written in a different script (e.g. Greek) is a word too if the font encodes its letters.

## 18. Tile point limit includes the outer points
- **Context:** Decision 17 limited tiles to the first 24 characters of a word. Since each curve now also has a point before and after the word (SPEC Part 2 item 18), the limit had to say whether it counts those.
- **Decision:** Tiles show at most 26 points: the point before, up to 24 letters, and the point after. For longer words the curve is cut after the 25th point, so the point after the word isn't shown.
- **Consequences:** Words of up to 24 letters show completely; very long words lose their last letters and the point after them on the tile (the main graph still shows everything).
