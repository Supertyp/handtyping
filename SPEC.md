# SPEC: handtyping

# Part 1: PUA glyph duplication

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

---

# Part 2: Writing with a typing signature

## Purpose

Let people write text whose underlying characters record how fast each letter was typed. The text looks normal in the HT font, but each letter is one of its 20 PUA versions, chosen by the time since the previous keystroke. Copying the text keeps the signature; pasting it back into the writing page shows it again. A live graph shows the signature as it is written.

## Users and context

- Same users and local web app as Part 1.
- For the prototype, the font and mapping are fixed: the files in the `test_font/` folder.

## What the software does

### Landing page
1. The start page offers two choices: make a font (the Part 1 page) and write (the writing page).

### Writing
2. The writing page has a text area that displays text in the font from `test_font/`, using the mapping from `test_font/`.
3. When the user types a character that has a single-character entry in the mapping, the time since the previous keystroke chooses its version: under 0.05 s is version 1, 0.05 s up to 0.10 s is version 2, and so on; 0.95 s and longer is version 20. "Previous keystroke" means the previous key that typed or deleted text; keys that only move the cursor don't count.
4. The first character typed on the page has no previous keystroke and gets version 20.
5. Version *n* of a character is the *n*-th code point listed for it in the mapping. The text area stores that code point, so the letter looks normal but carries its version.
6. Accented letters typed with two keys (e.g. ¨ then a) become one precomposed character (ä) and are timed when the finished letter appears.
7. Characters with no single-character entry in the mapping (e.g. new line, emoji) are inserted unchanged. Ligatures are never used: each character is encoded on its own.
8. Holding a key down repeats it; each repeat is timed like a keystroke.
9. Backspace and Delete remove characters as usual.

### Copy and paste
10. Copying from the text area copies the encoded text (the PUA code points).
11. Pasting into the text area: characters that are already encoded with this mapping keep their version; other characters that have an entry in the mapping become version 1; all remaining characters are inserted unchanged.

### Graph
12. Below the text area, a graph shows the signature of the text currently in the text area: one point per encoded character, in text order, joined into a line like a fever chart.
13. The horizontal axis is the character's position; the vertical axis is the time band of its version, from 0 s (version 1) at the bottom to 1 s (version 20) at the top, so slower typing draws higher. Faint lines mark the 20 bands.
14. The graph updates as the text changes: typing adds points, deleting removes them, pasting adds a flat line (outside text) or the pasted signature (encoded text).

### Errors
15. If the font or mapping in `test_font/` is missing or unreadable, the writing page says so instead of showing the text area.

### Word tiles

16. Below the graph, the page shows one tile for each distinct word in the text. A word is a run of letters (including accented letters and ß); an apostrophe between two letters belongs to the word; anything else (spaces, punctuation, digits, new lines) separates words. Words that differ only in capitals ("The", "the") share one tile.
17. A word counts once it is finished, that is, once a character that isn't part of a word follows it. The word being typed at the end of the text has no tile yet.
18. Each tile shows the word (in lower case), how often it occurs, and a small graph with the same vertical axis and 20 bands as the main graph, with one point for the keystroke just before the word, one point per character of the word, and one point for the keystroke just after it: " the " has five points. The two outer points are always labelled as a space, whatever character was actually typed there (space, punctuation, new line, …).
19. Each occurrence of the word draws a thin curve of the versions of the character before it, its own characters and the character after it. A bold curve on top shows the average version of each point across all occurrences, so the typical way the word is typed stands out. If an occurrence has no encoded character before or after it (at the very start of the text, or next to a new line or another character the font doesn't encode), that point counts as a gap of 0 seconds, that is, version 1.
20. Tiles are ordered by how often the word occurs, most frequent first; words that occur equally often keep the order in which they first appear.
21. The tiles are built from the text currently in the text area and update whenever it changes, like the graph. Pasted outside text therefore adds flat version-1 curves and pasted encoded text adds its own curves. Words containing a character that isn't encoded get no tile.

## Acceptance criteria

- **AC-18** The start page links to the font maker and the writing page, and the font maker works as before from its link.
- **AC-19** The writing page's text area uses the font from `test_font/`.
- **AC-20** A character typed *t* seconds after the previous keystroke is stored as its version min(⌊*t* / 0.05⌋ + 1, 20) code point from the mapping. Checked at least at 0, 0.049, 0.05, 0.5, 0.95, 0.999 and 5 seconds.
- **AC-21** The first character typed on the page gets version 20.
- **AC-22** Text typed in the text area displays the same as the same text in the original letters of the font: the same letter shapes in the same positions. Small differences in edge smoothing (anti-aliasing) caused by hinting or by flattened accented letters are allowed.
- **AC-23** A letter typed with a dead key (¨ then a) is stored as one encoded "ä".
- **AC-24** Characters without a single-character mapping entry are stored unchanged and have no graph point; typing "fi" never produces the fi ligature's code points.
- **AC-25** Backspace and Delete remove characters and their graph points.
- **AC-26** Pasting outside text encodes every mapped character as version 1, drawing a flat line at the bottom of the graph.
- **AC-27** Copying encoded text from the text area and pasting it back keeps every character's version: the pasted part of the graph matches the original.
- **AC-28** The graph has one point per encoded character in text order, is higher for slower typing, shows the 20 bands, and updates after every change.
- **AC-29** If the `test_font/` files are missing, the writing page shows a clear message.
- **AC-30** There is one tile per distinct finished word: "The the, the." gives one tile "the" with 3 occurrences; "don't" and "grüße" are single words; "a1b" is two words.
- **AC-31** The unfinished word at the end of the text has no tile; typing a space or punctuation after it adds it.
- **AC-32** A word occurring *n* times has *n* thin curves and one bold average curve; each thin curve's points are the versions of the character before the occurrence, its characters and the character after it, and the bold curve's points are their averages.
- **AC-33** Tiles are ordered by number of occurrences, most first, ties in order of first appearance.
- **AC-34** Tiles update after typing, deleting and pasting: deleting a word removes its curve (and the tile when it was the last occurrence); pasted outside text adds flat version-1 curves; pasted encoded text adds curves whose letter points match the original ones, and whose outer points match too when the neighbouring keystrokes were copied with it.
- **AC-35** "it" has 4 points and "tree" 6; the outer points are labelled as a space even when the neighbouring character is punctuation; a word at the very start of the text, or next to a character that isn't encoded, has version 1 as its point on that side.

## Non-goals

- Choosing a different font or mapping (fixed to `test_font/` for the prototype).
- Ligatures.
- Reading signatures anywhere except by pasting into the writing page.
- Saving, loading or exporting documents, other than copying the text.
- Converting encoded text back to plain text.
- Undo and redo (they may not work reliably in the text area).
- Input methods for scripts that compose many keystrokes into one character (e.g. Chinese, Japanese), and touch-screen keyboards.
- Protecting the mapping: the writing page sends it to the browser.
- Word tiles across texts or sessions: the tiles only reflect the text currently in the text area.
