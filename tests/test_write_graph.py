"""Part 2 step 4: the live graph in the browser (AC-25, AC-26, AC-27, AC-28)."""

import pytest


@pytest.fixture
def writer(page, live_server):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.clock.install(time=0)
    page.clock.pause_at(1000)
    page.goto(live_server + "/write")
    page.wait_for_selector("body[data-ready]", state="attached", timeout=10_000)
    page.click("#text")
    return page


def points(page):
    """[(version, y)] of the graph's points, in order."""
    return page.eval_on_selector_all(
        "#graph .point", "els => els.map(e => [Number(e.dataset.version), Number(e.getAttribute('cy'))])"
    )


def versions(page):
    return [v for v, _ in points(page)]


def type_with_gaps(page, keys_and_gaps):
    for gap, key in keys_and_gaps:
        if gap:
            page.clock.run_for(gap)
        page.keyboard.press(key)


def test_graph_follows_typing(writer, decode):
    """AC-28: one point per encoded character, in order, updated live."""
    assert versions(writer) == []
    writer.keyboard.press("a")
    assert versions(writer) == [20]
    type_with_gaps(writer, [(100, "f"), (30, "Enter"), (500, "i")])
    assert versions(writer) == [v for _, v in decode(writer.input_value("#text"))] == [20, 3, 11]


def test_slower_is_higher(writer):
    type_with_gaps(writer, [(None, "a"), (20, "a"), (200, "a"), (600, "a")])
    ys = [y for _, y in points(writer)]
    assert ys[1] > ys[2] > ys[3] > ys[0] - 0.001  # v1 lowest; v20 (first) highest


def test_graph_shows_the_twenty_bands(writer):
    assert writer.locator("#graph .band").count() == 21


def test_deleting_removes_points(writer):
    """AC-25."""
    type_with_gaps(writer, [(None, "a"), (100, "f"), (100, "i")])
    writer.keyboard.press("Backspace")
    assert versions(writer) == [20, 3]
    writer.keyboard.press("Control+a")
    writer.keyboard.press("Delete")
    assert versions(writer) == []


def test_pasted_outside_text_is_a_flat_line_at_the_bottom(writer):
    """AC-26."""
    writer.evaluate("t => navigator.clipboard.writeText(t)", "fall a fill")  # only letters the test font has
    writer.keyboard.press("Control+v")
    pts = points(writer)
    assert [v for v, _ in pts] == [1] * 11
    assert len({y for _, y in pts}) == 1


def test_pasted_signature_matches_the_original(writer):
    """AC-27."""
    type_with_gaps(writer, [(None, "a"), (120, "f"), (40, "i"), (700, "l")])
    before = points(writer)
    writer.keyboard.press("Control+a")
    writer.keyboard.press("Control+c")
    writer.keyboard.press("End")
    writer.keyboard.press("Control+v")
    after = points(writer)
    assert [v for v, _ in after] == [v for v, _ in before] * 2
    assert [y for _, y in after[4:]] == [y for _, y in before]


def test_long_text_scrolls_to_the_newest_point(writer):
    writer.evaluate("t => navigator.clipboard.writeText(t)", "a" * 300)
    writer.keyboard.press("Control+v")
    scroll = writer.eval_on_selector(
        "#graph", "g => ({left: g.scrollLeft, max: g.scrollWidth - g.clientWidth})"
    )
    assert scroll["max"] > 0
    assert abs(scroll["left"] - scroll["max"]) <= 1
