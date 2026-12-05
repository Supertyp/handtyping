"""Part 2 step 3: writing in a real browser (AC-20 to AC-27).

Playwright fakes the page's clock, so gaps between keystrokes are exact.
"""

import pytest

SELECT_ALL = "Control+a"


@pytest.fixture
def writer(page, live_server):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.clock.install(time=0)
    page.clock.pause_at(1000)
    page.goto(live_server + "/write")
    page.wait_for_selector("body[data-ready]", state="attached", timeout=10_000)
    page.click("#text")
    return page


def value(page):
    return page.input_value("#text")


def type_with_gaps(page, keys_and_gaps):
    """[(gap_ms, key)]: wait gap_ms on the fake clock, then press key."""
    for gap, key in keys_and_gaps:
        if gap:
            page.clock.run_for(gap)
        page.keyboard.press(key)


def test_typed_letters_get_version_from_gap(writer, decode):
    """AC-20, AC-21."""
    gaps = [None, 0, 49, 50, 150, 500, 950, 999, 5000]
    type_with_gaps(writer, [(g, "a") for g in gaps])
    assert decode(value(writer)) == [("a", v) for v in [20, 1, 1, 2, 4, 11, 20, 20, 20]]
    assert len(value(writer)) == len(gaps)  # every letter encoded, nothing else


def test_space_is_encoded_too(writer, decode):
    type_with_gaps(writer, [(None, "a"), (100, "Space"), (60, "a")])
    assert decode(value(writer)) == [("a", 20), (" ", 3), ("a", 2)]


def test_backspace_and_delete_remove_characters(writer, decode):
    """AC-25, and deleting counts as a keystroke for the next letter's timing."""
    type_with_gaps(writer, [(None, "a"), (100, "f"), (100, "i")])
    writer.keyboard.press("Backspace")
    assert [c for c, _ in decode(value(writer))] == ["a", "f"]
    writer.keyboard.press("Home")
    writer.keyboard.press("Delete")
    assert [c for c, _ in decode(value(writer))] == ["f"]
    writer.keyboard.press("End")
    writer.clock.run_for(300)
    writer.keyboard.press("Backspace")
    writer.clock.run_for(100)
    writer.keyboard.press("a")
    assert decode(value(writer)) == [("a", 3)]


def test_cursor_keys_do_not_reset_the_timer(writer, decode):
    type_with_gaps(writer, [(None, "a"), (300, "ArrowLeft"), (100, "f")])
    assert decode(value(writer)) == [("f", 9), ("a", 20)]  # 400 ms gap; inserted before 'a'


def test_dead_key_accent_becomes_one_encoded_letter(writer, decode):
    """AC-23: an input-method composition (¨ then a) is committed as ä."""
    writer.keyboard.press("a")
    writer.clock.run_for(200)
    cdp = writer.context.new_cdp_session(writer)
    cdp.send("Input.imeSetComposition", {"text": "¨", "selectionStart": 1, "selectionEnd": 1})
    cdp.send("Input.insertText", {"text": "ä"})
    assert decode(value(writer)) == [("a", 20), ("ä", 5)]
    assert len(value(writer)) == 2


def test_decomposed_accent_from_input_becomes_one_encoded_letter(writer, decode):
    """Some systems deliver a + combining diaeresis; it's stored as one ä."""
    writer.keyboard.insert_text("ä")
    assert decode(value(writer)) == [("ä", 20)]
    assert len(value(writer)) == 1


def test_unmapped_characters_unchanged_and_no_ligatures(writer, decode):
    """AC-24."""
    type_with_gaps(writer, [(None, "f"), (60, "i"), (60, "Enter")])
    writer.keyboard.insert_text("😀")
    text = value(writer)
    assert decode(text) == [("f", 20), ("i", 2)]
    assert text.endswith("\n😀")


def paste(page, text):
    page.evaluate("t => navigator.clipboard.writeText(t)", text)
    page.keyboard.press("Control+v")


def test_pasting_outside_text_gives_version_1(writer, decode):
    """AC-26."""
    paste(writer, "a fa\nß?")
    text = value(writer)
    assert decode(text) == [(c, 1) for c in ["a", " ", "f", "a", "ß"]]
    assert "\n" in text and text.endswith("?")


def test_copy_and_paste_keeps_the_signature(writer, decode):
    """AC-27."""
    type_with_gaps(writer, [(None, "a"), (120, "f"), (40, "i"), (700, "l")])
    original = decode(value(writer))
    writer.keyboard.press(SELECT_ALL)
    writer.keyboard.press("Control+c")
    writer.keyboard.press("End")
    writer.keyboard.press("Control+v")
    assert decode(value(writer)) == original + original


def test_paste_counts_as_a_keystroke(writer, decode):
    paste(writer, "a")
    writer.clock.run_for(100)
    writer.keyboard.press("f")
    assert decode(value(writer)) == [("a", 1), ("f", 3)]
