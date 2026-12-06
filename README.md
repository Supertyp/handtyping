# handtyping

A prototype in two parts:

- **Make a font (Part 1):** upload a TrueType font and get it back with 20 real copies of every character and ligature at random places in the Unicode Private Use Area (PUA), plus a JSON mapping file that records where each copy is.
- **Write (Part 2):** type in that font. Each letter is stored as one of its 20 copies, chosen by the time since the previous keystroke (50 ms steps), so the text carries a typing signature. A live graph shows it, and a tile per word overlays every occurrence of that word, including the keystrokes just before and after it, with its average, showing how you typically type it. Copying and pasting the text back keeps the signature.

- What it must do: [SPEC.md](SPEC.md)
- Implementation decisions: [DECISIONS.md](DECISIONS.md)
- Working rules for this project: [CLAUDE.md](CLAUDE.md)

## Setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

The full test suite also needs Node.js (for the JavaScript unit tests) and a headless Chromium (for the browser tests):

```bash
uv run playwright install chromium
sudo apt-get install libnss3 libnspr4   # or, without sudo: scripts/fetch-browser-libs.sh
```

## Run the web app

```bash
uv run python -m handtyping.web
```

Open http://127.0.0.1:5000 and choose **Make a font** or **Write**. The server listens only on this machine. Stop it with Ctrl+C (Ctrl+Z only pauses it and keeps port 5000 busy).

**Make a font** (`/maker`): choose a `.ttf` file, confirm you have the right to modify it, and download the font and the mapping file.

**Write** (`/write`): uses the one `.ttf` and one `.mapping.json` in `test_font/` (not in git; put a font and mapping from the font maker there). To use another folder, set `HANDTYPING_WRITE_DIR=/path/to/folder`. The files are re-read on every page load.

Results are kept in `storage/<id>/` (output font, mapping, `metadata.json`). To store them somewhere else, set `HANDTYPING_STORAGE=/path/to/folder`. The folder is not in git. The mapping files are the keys to encoded text, so keep this folder private.

## Run the tests

```bash
uv run pytest
```

This takes about 45 seconds and runs everything: Python tests, the JavaScript unit tests (`tests/js/`, also runnable alone with `npm test`) and the browser tests. Most of the time goes on the tests with a real font (`tests/test_real_font.py`, `tests/test_write_display.py`).

## Code layout

| Path | What it does |
|------|--------------|
| `handtyping/analysis.py` | Finds the text units: each character, and each ligature's character sequence |
| `handtyping/copies.py` | Makes the glyph copies (flattened, randomly named, shuffled) |
| `handtyping/placement.py` | Picks random PUA code points; checks size limits |
| `handtyping/build.py` | Validates the upload and builds the output font (character map, names) |
| `handtyping/mapping.py` | Writes the JSON mapping file |
| `handtyping/storage.py` | Keeps every result with an ID and timestamp |
| `handtyping/service.py` | Build, then store |
| `handtyping/web/__init__.py` | Flask app: landing page, font maker, writing page |
| `handtyping/web/static/encoder.js` | Typing signature: time → version, encoding typed and pasted text, reading versions back |
| `handtyping/web/static/write.js` | Writing page: keystrokes, accents, paste, copy |
| `handtyping/web/static/graph.js` | The signature graph (SVG) |
| `handtyping/web/static/words.js` | Word tiles: finds finished words, groups them, averages |
| `handtyping/web/static/tiles.js` | Word tiles: draws a small graph per word |
| `tests/fonts.py` | Builds the small test fonts in code |
| `tests/data/` | A real font (DejaVu Sans Mono Oblique, Bitstream Vera licence) for end-to-end tests |
| `tests/js/` | JavaScript unit tests (Node's built-in test runner) |
| `tests/test_write_*.py` | Writing page tests: routes, browser behaviour, graph, display |
| `scripts/fetch-browser-libs.sh` | Gets Chromium's libraries without sudo |

## Acceptance criteria and their tests

| AC | Tests |
|----|-------|
| AC-1 font and mapping downloadable | `test_web.py::test_valid_upload_gives_font_and_mapping_downloads` |
| AC-2 rights box required | `test_web.py::test_upload_page_has_form_with_required_rights_box`, `::test_upload_without_rights_confirmation_is_refused` |
| AC-3 20 code points per character | `test_analysis.py::test_every_mapped_character_is_a_unit`, `test_mapping.py::test_every_character_has_twenty_codepoints`, `test_real_font.py::test_every_character_and_ligature_has_twenty_codepoints` |
| AC-4 20 code points per ligature | `test_analysis.py::test_ligatures_standing_for_text_are_units`, `::test_glyphs_without_text_are_skipped`, `test_mapping.py::test_every_ligature_has_twenty_codepoints` |
| AC-5 same outline and advance | `test_copies.py::test_copies_have_same_outline_and_advance`, `test_build.py::test_every_pua_codepoint_draws_its_original`, `::test_glyphs_keep_position_when_stored_box_is_off`, `test_real_font.py::test_every_codepoint_draws_a_distinct_flat_copy_of_its_original` |
| AC-6 every copy a distinct glyph | `test_copies.py::test_copies_are_distinct_new_glyphs`, `test_real_font.py::test_every_codepoint_draws_a_distinct_flat_copy_of_its_original` |
| AC-7 no composites, names don't reveal original | `test_copies.py::test_no_copy_is_composite`, `::test_copy_names_do_not_reveal_original` |
| AC-8 code points distinct, in PUA, unused | `test_placement.py::test_codepoints_distinct_in_range_and_unused`, `test_real_font.py::test_codepoints_fill_bmp_pua_then_supplementary` |
| AC-9 supplementary PUA only when BMP PUA full | `test_placement.py::test_small_set_stays_in_bmp`, `::test_supplementary_only_once_bmp_is_full`, `test_build.py::test_large_font_uses_supplementary_pua_and_still_works` |
| AC-10 original characters unchanged | `test_build.py::test_original_characters_draw_as_before`, `::test_glyphs_keep_position_when_stored_box_is_off`, `test_real_font.py::test_original_text_renders_unchanged` |
| AC-11 different placement each run | `test_placement.py::test_placement_differs_between_runs`, `test_build.py::test_two_builds_differ`, `test_real_font.py::test_two_runs_differ` |
| AC-12 umlauts and ligatures covered | `test_analysis.py::test_umlaut_and_sharp_s_are_units`, `test_copies.py::test_umlaut_copy_matches_composite_original`, `test_real_font.py::test_every_character_and_ligature_has_twenty_codepoints` |
| AC-13 results stored, upload not | `test_storage.py::test_result_is_stored_with_id_and_timestamp`, `::test_original_upload_is_not_stored` |
| AC-14 invalid/unsupported rejected, nothing stored | `test_validation.py` (all), `test_storage.py::test_nothing_stored_on_failure`, `test_web.py::test_rejected_font_shows_message_and_stores_nothing` |
| AC-15 too-large font rejected, nothing stored | `test_placement.py::test_too_many_glyphs_rejected`, `::test_pua_exhausted_rejected`, `test_validation.py::test_oversized_font_rejected`, `test_real_font.py::test_too_large_real_font_is_rejected` |
| AC-16 output valid | `test_build.py::test_output_passes_fonttools_and_ots`, `test_real_font.py::test_output_is_valid_and_renamed` |
| AC-17 renamed with suffix | `test_build.py::test_output_font_is_renamed`, `test_real_font.py::test_output_is_valid_and_renamed` |
| AC-18 landing page links to maker and writer | `test_write_routes.py::test_landing_page_links_to_maker_and_writer`, `::test_maker_page_has_upload_form`, `test_web.py` (all, maker at `/maker`) |
| AC-19 text area uses the font from `test_font/` | `test_write_routes.py::test_writing_page_has_text_area_in_the_ht_font`, `::test_font_is_served`, `test_write_display.py::test_text_area_uses_the_ht_font` |
| AC-20 version from the gap since the previous keystroke | `tests/js/encoder.test.js` ("time bands of 50 ms…"), `test_write_browser.py::test_typed_letters_get_version_from_gap`, `::test_backspace_and_delete_remove_characters`, `::test_cursor_keys_do_not_reset_the_timer` |
| AC-21 first character is version 20 | `tests/js/encoder.test.js` ("first keystroke…"), `test_write_browser.py::test_typed_letters_get_version_from_gap` |
| AC-22 typed text looks like plain text | `test_write_display.py::test_typed_text_looks_like_plain_text`, `::test_comparison_catches_a_wrong_letter` |
| AC-23 dead-key accent stored as one encoded letter | `test_write_browser.py::test_dead_key_accent_becomes_one_encoded_letter`, `::test_decomposed_accent_from_input_becomes_one_encoded_letter` |
| AC-24 unmapped characters unchanged, no ligatures | `tests/js/encoder.test.js` ("unmapped characters…"), `test_write_browser.py::test_unmapped_characters_unchanged_and_no_ligatures` |
| AC-25 Backspace/Delete remove characters and points | `test_write_browser.py::test_backspace_and_delete_remove_characters`, `test_write_graph.py::test_deleting_removes_points` |
| AC-26 pasted outside text is a flat line of version 1 | `tests/js/encoder.test.js` ("pasted plain text…"), `test_write_browser.py::test_pasting_outside_text_gives_version_1`, `test_write_graph.py::test_pasted_outside_text_is_a_flat_line_at_the_bottom` |
| AC-27 copy and paste keeps the signature | `tests/js/encoder.test.js` ("pasted encoded text…"), `test_write_browser.py::test_copy_and_paste_keeps_the_signature`, `test_write_graph.py::test_pasted_signature_matches_the_original` |
| AC-28 graph: points in order, slower is higher, bands, live | `tests/js/graph.test.js` (all), `test_write_graph.py::test_graph_follows_typing`, `::test_slower_is_higher`, `::test_graph_shows_the_twenty_bands` |
| AC-29 missing files give a clear message | `test_write_routes.py::test_missing_folder_shows_message`, `::test_missing_mapping_shows_message`, `::test_unreadable_mapping_shows_message`, `::test_unreadable_font_shows_message`, `::test_two_fonts_show_message` |
| AC-30 one tile per distinct finished word | `tests/js/words.test.js` ("words are runs of letters…", "apostrophes inside a word…", "digits, punctuation and new lines…"), `test_write_tiles.py::test_repeated_word_gives_one_tile_with_a_curve_per_occurrence`, `::test_words_with_accented_letters_get_tiles` |
| AC-31 unfinished last word has no tile | `tests/js/words.test.js` ("the word at the end…"), `test_write_tiles.py::test_unfinished_word_has_no_tile_until_a_separator` |
| AC-32 a curve per occurrence plus the average | `tests/js/words.test.js` ("tiles: one per word…"), `tests/js/tiles.test.js` (all), `test_write_tiles.py::test_repeated_word_gives_one_tile_with_a_curve_per_occurrence` |
| AC-33 tiles ordered by count, ties by first appearance | `tests/js/words.test.js` ("tiles are ordered by count…"), `test_write_tiles.py::test_tiles_ordered_by_count_then_first_appearance` |
| AC-34 tiles update after typing, deleting and pasting | `test_write_tiles.py::test_deleting_updates_and_removes_tiles`, `::test_pasted_outside_text_adds_flat_curves`, `::test_pasted_encoded_text_adds_matching_curves` |
| AC-35 outer points: "it" has 4, blank labels, version 1 without a neighbour | `tests/js/words.test.js` ("\"it\" has 4 points…", "punctuation neighbours…", "no encoded neighbour…"), `tests/js/tiles.test.js` ("outer points have blank labels…"), `test_write_tiles.py::test_word_before_a_new_line_ends_with_version_1`, `::test_outer_points_have_blank_labels` |
