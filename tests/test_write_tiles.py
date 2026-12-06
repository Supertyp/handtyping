"""Word tiles on the writing page (AC-30 to AC-35).

Each curve is [before, ...letters, after]: the keystrokes around the word,
version 1 where there is no encoded neighbour.

The small test font has the letters a, f, i, l, ä, ß, so the words here are
built from those ("fall", "ill", "fill").
"""

import pytest

# Tile geometry (tiles.js): band height 5 px, plot top 8 px, 20 bands.
BAND, TOP, PLOT = 5, 8, 100


@pytest.fixture
def writer(page, live_server):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.clock.install(time=0)
    page.clock.pause_at(1000)
    page.goto(live_server + "/write")
    page.wait_for_selector("body[data-ready]", state="attached", timeout=10_000)
    page.click("#text")
    return page


def tiles(page):
    """[(word, count, [curve versions...], average versions)] in page order."""
    raw = page.eval_on_selector_all(
        "#tiles .tile",
        """els => els.map(t => [
            t.querySelector('.tile-word').textContent,
            t.querySelector('.tile-count').textContent,
            [...t.querySelectorAll('.occurrence')].map(p => p.getAttribute('points')),
            t.querySelector('.average').getAttribute('points'),
        ])""",
    )

    def versions(points):
        return [round((TOP + PLOT - float(p.split(",")[1])) / BAND + 0.5, 3) for p in points.split()]

    return [(w, int(c.lstrip("×")), [versions(p) for p in occ], versions(avg)) for w, c, occ, avg in raw]


def type_with_gaps(page, keys_and_gaps):
    for gap, key in keys_and_gaps:
        if gap:
            page.clock.run_for(gap)
        if len(key) == 1 and not key.isascii():
            page.keyboard.insert_text(key)  # e.g. "ä": not a key on a US keyboard
        else:
            page.keyboard.press(key)


def type_word(page, word, gap_ms):
    """Type `word` then a space, each key `gap_ms` after the previous one."""
    type_with_gaps(page, [(gap_ms, ch) for ch in word] + [(gap_ms, "Space")])


def test_repeated_word_gives_one_tile_with_a_curve_per_occurrence(writer):
    """AC-30, AC-32."""
    type_word(writer, "fall", 100)  # first key: no previous one -> version 20
    type_word(writer, "fall", 300)
    [(word, count, curves, average)] = tiles(writer)
    assert (word, count) == ("fall", 2)
    # start of text -> 1 | f a l l | space; the space between the words counts for both
    assert curves == [[1, 20, 3, 3, 3, 3], [3, 7, 7, 7, 7, 7]]
    assert average == [2, 13.5, 5, 5, 5, 5]


def test_word_before_a_new_line_ends_with_version_1(writer):
    """AC-35: a new line isn't encoded, so the point after the word is version 1."""
    type_with_gaps(writer, [(None, "Space"), (400, "i"), (400, "l"), (400, "l"), (400, "Enter")])
    assert tiles(writer)[0][2] == [[20, 9, 9, 9, 1]]


def test_outer_points_have_blank_labels(writer):
    """AC-35."""
    type_word(writer, "ill", 100)
    labels = writer.eval_on_selector_all("#tiles .tile .tile-letter", "els => els.map(e => e.textContent)")
    assert labels == ["", "i", "l", "l", ""]


def test_words_with_accented_letters_get_tiles(writer):
    # (The capitals rule is covered in tests/js/words.test.js; this font has no capitals.)
    type_word(writer, "fäll", 0)
    type_word(writer, "fäll", 0)
    assert [(w, c) for w, c, _, _ in tiles(writer)] == [("fäll", 2)]


def test_unfinished_word_has_no_tile_until_a_separator(writer):
    """AC-31."""
    type_with_gaps(writer, [(None, "f"), (50, "a"), (50, "l"), (50, "l")])
    assert tiles(writer) == []
    writer.keyboard.press("Space")
    assert [w for w, *_ in tiles(writer)] == ["fall"]


def test_deleting_updates_and_removes_tiles(writer):
    """AC-34."""
    type_word(writer, "fall", 100)
    type_word(writer, "fall", 100)
    writer.keyboard.press("Backspace")  # "fall fall" -> second one unfinished
    assert [(w, c) for w, c, *_ in tiles(writer)] == [("fall", 1)]
    writer.keyboard.press("Control+a")
    writer.keyboard.press("Delete")
    assert tiles(writer) == []


def paste(page, text):
    page.evaluate("t => navigator.clipboard.writeText(t)", text)
    page.keyboard.press("Control+v")


def test_pasted_outside_text_adds_flat_curves(writer):
    """AC-34."""
    paste(writer, "fall ill ")
    assert tiles(writer) == [
        ("fall", 1, [[1, 1, 1, 1, 1, 1]], [1, 1, 1, 1, 1, 1]),
        ("ill", 1, [[1, 1, 1, 1, 1]], [1, 1, 1, 1, 1]),
    ]


def test_pasted_encoded_text_adds_matching_curves(writer):
    """AC-34."""
    type_word(writer, "fill", 250)
    [(_, _, [original], _)] = tiles(writer)
    writer.keyboard.press("Control+a")
    writer.keyboard.press("Control+c")
    writer.keyboard.press("End")
    writer.keyboard.press("Control+v")
    [(word, count, [first, pasted], _)] = tiles(writer)
    assert (word, count) == ("fill", 2)
    assert first == original
    # Letters and the copied space after the word match the original. The point
    # before comes from the new position (the space typed before the paste).
    assert pasted[1:] == original[1:]
    assert pasted[0] == original[-1]


def test_tiles_ordered_by_count_then_first_appearance(writer):
    """AC-33."""
    paste(writer, "ill fall a fall a ill fill ")
    assert [(w, c) for w, c, *_ in tiles(writer)] == [("ill", 2), ("fall", 2), ("a", 2), ("fill", 1)]
