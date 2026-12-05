# Plan: Word tiles

Branch: `word-tiles` (starts from `part2-writing`). Covers SPEC.md Part 2 items 16–21, AC-30 to AC-34.
Tests are written before code in every step; a step is done when its tests pass.

## Approach

- Same pattern as the main graph: pure logic in a browser-free JS module, unit-tested with Node; drawing in a second module; the page redraws everything from the text after every change.
- `words.js`: decode the text (each encoded character → its letter and version), split it into finished words, group them case-insensitively, compute averages and order the tiles.
- `tiles.js`: draw the tiles as small SVG graphs, reusing the main graph's vertical scale (same 20 bands, scaled down).
- `write.js`: after every change, redraw the graph and the tiles.

## Steps

| # | Step | Tests that show it is done | ACs |
|---|------|----------------------------|-----|
| 1 | **Finding words** (`words.js`): decode, split into words, keep finished words only, skip words with unencoded characters. | Node tests: "The the, the." → one word "the" ×3; "don't" and "grüße" are one word each (also with ’); "a1b" → "a", "b"; the last word counts only once a non-letter follows; a word with a letter the mapping lacks gets no tile; new lines and punctuation separate words. | 30, 31 |
| 2 | **Grouping** (`words.js`): one tile per lower-case word with its occurrences' versions, the per-character average, the count; order by count, ties by first appearance. | Node tests: curves equal each occurrence's versions; average is the per-position mean; order "and and the the the a" → the, and, a; ties keep first-appearance order. | 32, 33 |
| 3 | **Drawing tiles** (`tiles.js`): word + count, 20 bands, thin curve per occurrence, bold average curve, letters along the bottom. | Node tests on the SVG: number of thin curves = count; one bold curve; point heights match versions (same scale as the main graph); 21 band lines; word and count shown. | 32 |
| 4 | **On the page**: tiles below the graph, live updates. | Playwright with faked clock: typing "the the " gives one tile with 2 curves matching the typed gaps; unfinished word has no tile until a space; Backspace into a word removes its curve, deleting the last occurrence removes the tile; pasted outside text adds flat curves; copy + paste adds curves equal to the originals; tile order in the page follows counts. | 30, 31, 32, 33, 34 |
| 5 | README: what the tiles show; traceability rows for AC-30 to AC-34. | All tests pass; every AC traced. | all |

## Decisions I expect to log (and flag to you)

- Both the straight apostrophe (') and the typographic one (’) count as apostrophes inside words.
- Lower case uses the browser's standard, language-independent lower-casing.
- If occurrences of a word differ in length (rare: some capital letters lower-case to two characters), the average for each position uses the occurrences that have that position.
- Tile size: about 160 × 140 px, wrapping in a grid; tiles show at most the first 24 characters of very long words.

## Open questions

None.
