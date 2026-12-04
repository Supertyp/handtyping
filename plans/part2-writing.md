# Plan: Part 2 — Writing with a typing signature

Branch: `part2-writing`. Covers SPEC.md Part 2 (AC-18 to AC-29).
Tests are written before code in every step; a step is done when its tests pass.

## Approach

- **Timing and encoding happen in the browser** (JavaScript), because that's where keystrokes are. The server only serves the pages, the font and the mapping.
- Encoding logic is a separate plain JS module (`encoder.js`) with no browser dependencies, so it can be unit-tested with Node's built-in test runner (no extra tools).
- The page uses a normal `<textarea>`. Typing and pasting are intercepted (`beforeinput`) and replaced by the encoded characters; deleting is left to the browser. Two-key accents arrive as a "composition" and are replaced when it finishes.
- Time is read from `performance.now()` (millisecond precision, unaffected by clock changes).
- The graph is plain SVG drawn by the page, no chart library.
- **End-to-end browser tests** use Playwright with headless Chromium, driven from pytest. Playwright can fake the page's clock, so "type a key 0.05 s later" is exact and the timing tests are reliable.
- Flask: `/` becomes the landing page; the font maker moves to `/maker`; the writing page is `/write`, with `/write/font` and `/write/mapping` serving the files from `test_font/`. The folder can be changed with `HANDTYPING_WRITE_DIR` (tests use their own font).

## Steps

| # | Step | Tests that show it is done | ACs |
|---|------|----------------------------|-----|
| 0 | Setup: Playwright + Chromium installed; Node test runner works; a small test font + mapping for the writing tests, built with Part 1's code. | A trivial Playwright test opens a page; `node --test` runs. | – |
| 1 | **Encoder logic** (`encoder.js`): time → version; character + version → code point; reading a code point back as (character, version); encoding pasted text; signature of a text (list of versions). NFC for accents. | Node tests: version boundaries at 0, 0.049, 0.05, 0.5, 0.95, 0.999, 5 s; first character → 20; unmapped characters unchanged; ligatures never used; pasted plain text → version 1; pasted encoded text keeps versions; mixed text; supplementary-plane code points handled correctly. | 20, 21, 24, 26, 27 |
| 2 | **Server routes**: landing page, maker moved to `/maker`, writing page, font and mapping served, clear message if files missing. | pytest + Flask client: landing links; all Part 1 web tests pass at `/maker`; `/write` has the text area and font; font/mapping downloads; missing folder/files → message, no text area. | 18, 19, 29 |
| 3 | **Writing in the browser**: typing, deleting, dead-key accents, paste, copy. | Playwright with faked clock: typed text stored with exact versions (AC-20 boundaries, first char 20); Backspace/Delete; dead-key ä is one encoded character; pasting plain text → all version 1; copy then paste keeps versions; Enter stays a new line. | 20–27 |
| 4 | **Graph**: points from the text, bands, live updates. | Playwright: one point per encoded character, in order; higher for slower; 20 band lines; updates after typing, deleting and pasting; flat line for pasted plain text. | 25, 26, 27, 28 |
| 5 | **Display check**: encoded text looks the same as plain text. | Playwright screenshot: text area with encoded text vs. the same text in original characters, same font and styling: pixel-identical. | 22 |
| 6 | README update (how to use the writing page, traceability table for AC-18 to AC-29). | All tests pass; every AC traced. | all |

## Decisions I expect to log (and flag to you)

- Paste also counts as a keystroke for timing (the next typed letter is timed from the paste), like typing and deleting.
- The graph shows each point at the middle of its band (version 1 at 0.025 s, version 20 at 0.975 s).
- For long texts the graph keeps a fixed spacing per point and scrolls sideways, following the end of the text, rather than squeezing all points into the width.
- The test font for automated tests is generated, not the one in `test_font/` (that folder is not in git).

## Risks

- **Playwright needs some system libraries for Chromium.** If they are missing in WSL, installing them needs `sudo`, which only you can run. I'll tell you the exact command if it comes to that.
- **Simulating dead keys and the clipboard** in a headless browser is fiddly. If one of them can't be automated reliably, I'll say so and propose a manual check for that criterion instead of quietly skipping it.
- **AC-22 pixel-identical display**: copies have no hinting (Part 1 decision 4). On Linux Chromium this should make no difference, but if the screenshots differ I'll stop and raise it rather than loosen the test.

## Open questions

None at the moment.
