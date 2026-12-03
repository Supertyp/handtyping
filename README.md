# handtyping

Part 1 prototype: upload a TrueType font and get it back with 20 real copies of every character and ligature at random places in the Unicode Private Use Area (PUA), plus a JSON mapping file that records where each copy is.

- What it must do: [SPEC.md](SPEC.md)
- Implementation decisions: [DECISIONS.md](DECISIONS.md)
- Working rules for this project: [CLAUDE.md](CLAUDE.md)

## Setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Run the web page

```bash
uv run python -m handtyping.web
```

Open http://127.0.0.1:5000, choose a `.ttf` file, confirm you have the right to modify it, and download the font and the mapping file. The server listens only on this machine.

Results are kept in `storage/<id>/` (output font, mapping, `metadata.json`). To store them somewhere else, set `HANDTYPING_STORAGE=/path/to/folder`. The folder is not in git. The mapping files are the keys to encoded text, so keep this folder private.

## Run the tests

```bash
uv run pytest
```

This takes about 20 seconds; most of that is the end-to-end test on a real font (`tests/test_real_font.py`).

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
| `handtyping/web/` | Flask web page |
| `tests/fonts.py` | Builds the small test fonts in code |
| `tests/data/` | A real font (DejaVu Sans Mono Oblique, Bitstream Vera licence) for end-to-end tests |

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
