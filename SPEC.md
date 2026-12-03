# SPEC: handtyping — Part 1: PUA glyph duplication

## Purpose

Prepare a font for encoding documents so that the text is hard to scrape. A user uploads a TrueType font; the service returns a modified font in which every letter (including accented letters and ligatures) also exists as 20 real, separate glyph copies placed at random code points in the Unicode Private Use Area (PUA), together with a mapping file recording where each copy is. Text written with those PUA code points looks normal when displayed in the modified font but is meaningless without the mapping.

A later Part 2 will use the font and mapping to encode documents. It is out of scope here, but the mapping file must contain everything Part 2 needs.

## Users and context

- A small, known group of users. The prototype runs locally on the owner's machine or internal network. No login: anyone who can reach the local server can use it.
- Users interact through a web page; all font processing happens on a server.

## What the software does

### Upload
1. The user selects a TrueType font file (`.ttf`) on a web page.
2. The user must tick a box confirming they have the right to modify the font before they can submit.

### Selecting what to copy
3. A glyph is copied if it represents text:
   - every glyph reached from a character via the font's character map, and
   - every ligature glyph produced by the font's ligature substitutions, representing the sequence of characters it replaces (e.g. "ffi").
4. Glyphs that represent no text (e.g. `.notdef`, stylistic alternates, small caps) are not copied.

### Making the copies
5. Each copied glyph gets **20 copies**. Every copy is a real, separate glyph with the same outline and advance width as the original — not another code point pointing at the original glyph. Where the original scales or rotates part of the glyph, the flattened copy's coordinates are rounded to whole font units, so they may differ from the original by less than one font unit.
6. Copies must not reveal their origin:
   - composite glyphs (e.g. accented letters built from a base letter and a mark) are flattened into plain outlines in the copies, so a copy does not reference any other glyph;
   - copies have meaningless glyph names.
7. Copies carry no kerning or other positioning adjustments.

### Placing the copies
8. Each copy is assigned its own code point in the PUA, chosen at random. Code points the font already uses are never reassigned.
9. The Basic Multilingual Plane PUA (U+E000–U+F8FF) is used first; when it is full, the remaining copies go into Supplementary Private Use Area-A (U+F0000–U+FFFFD).
10. The placement is different on every run, even for the same input font.
11. All original characters keep working exactly as before.

### Output
12. The user downloads the modified font (TTF) and a mapping file.
13. The mapping file lists, for every character and every ligature sequence that was copied, the 20 PUA code points that display it. The mapping file is JSON, so that Part 2 can read it and a person can inspect it.
14. The output font has a new name: the original font's name with a suffix added, so it can be installed alongside the original without clashing.

### Retention
15. The service keeps every generated font and its mapping file, with an identifier and creation timestamp. The uploaded original font is not kept.
16. Retained results are kept indefinitely and stored as-is (unencrypted). They are for reference by the service operator; users have no page to browse or re-download them.

### Errors
17. A file that is not a valid TrueType font, or that the software does not support (see Non-goals), is rejected with a clear message, and nothing is stored.
18. A font that would exceed the TrueType limit of 65,535 glyphs, or run out of PUA code points, after copying is rejected with a clear message explaining why, and nothing is stored.

## Acceptance criteria

- **AC-1** Uploading a valid TTF with the rights box ticked produces a downloadable font and a downloadable mapping file.
- **AC-2** Submitting without ticking the rights box is not possible.
- **AC-3** For every character in the original font's character map, the mapping lists exactly 20 PUA code points.
- **AC-4** For every ligature in the original font that stands for a sequence of characters, the mapping lists exactly 20 PUA code points under that character sequence.
- **AC-5** Every PUA code point in the mapping displays, in the output font, a glyph with the same outline and advance width as the original it was copied from. For originals that scale or rotate a component, each outline point may differ by less than one font unit; all other outlines are identical.
- **AC-6** Every copy is a distinct glyph: no two mapped PUA code points share a glyph, and no copy is the original glyph.
- **AC-7** No copy is a composite glyph, and no copy's name contains the original glyph's name.
- **AC-8** All PUA code points in the mapping are distinct, lie in U+E000–U+F8FF or U+F0000–U+FFFFD, and none was already used by the original font.
- **AC-9** Supplementary PUA code points are used only if the BMP PUA has no free code points left.
- **AC-10** Every character in the original font maps to the same glyph outline and advance width in the output font as before.
- **AC-11** Processing the same font twice gives different placements.
- **AC-12** Accented letters (e.g. ä, ö, ü, é) and ligatures (e.g. fi, fl, ffi) in a test font are covered by AC-3 to AC-7.
- **AC-13** After a successful run, the generated font and mapping are stored with an identifier and timestamp; the original upload is not stored.
- **AC-14** An invalid or unsupported file is rejected with a message and nothing is stored.
- **AC-15** A font too large to fit 20 copies of every eligible glyph is rejected with a message saying so, and nothing is stored.
- **AC-16** The output font opens without errors in fontTools and in at least one common renderer or font validator.
- **AC-17** The output font's family name and full name each consist of the original's name followed by a suffix, and differ from the original's.

## Non-goals

- Part 2 (encoding documents). Only the mapping file it will need is in scope.
- Font formats other than plain TrueType `.ttf`: no OpenType/CFF (`.otf`), WOFF/WOFF2, font collections (`.ttc`) or variable fonts.
- Fonts too large to fit 20 copies (e.g. most CJK fonts).
- Altering copies (e.g. invisible outline changes) so they can't be matched to each other by shape.
- Kerning or other positioning for copies.
- Copies of glyphs that represent no text (alternates, small caps, etc.).
- Checking or enforcing font licences beyond the user's confirmation.
- Deploying to the public internet, user accounts, and protecting stored mappings (encryption, access control). This is a known gap: stored mappings are the keys to encoded documents.
- A user-facing history or re-download of past results.
- A configurable number of copies: it is fixed at 20.

## Technology

- Python server using fontTools; plain web page for upload and download; runs locally.
