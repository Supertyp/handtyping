"""Part 2 step 5: encoded text looks like plain text (AC-19, AC-22).

Uses an HT font built from the real DejaVu Sans Mono Oblique, the base font of
the prototype's test_font/. (That font has no kerning and no default
ligatures, so encoded text can look like plain text.)

AC-22 allows small edge-smoothing differences: copies have no hinting (Part 1
decision 4) and flattened accented letters aren't snapped to the pixel grid.
At this size hinting changes the smoothing of almost every edge pixel, so the
check is about *where* pixels differ, not how many: every differing pixel
must be within one pixel of a letter edge in both screenshots. A wrong,
missing or moved letter leaves differing pixels away from any shared edge.
"""

from io import BytesIO

import pytest
from PIL import Image, ImageChops, ImageFilter

TEXT = "Grüße aus Köln, Äpfel & Öl: fi fl — café? ÄÖÜ äöü ß 0123456789"


@pytest.fixture
def writer(page, real_live_server):
    page.clock.install(time=0)
    page.clock.pause_at(1000)
    page.goto(real_live_server + "/write")
    page.wait_for_selector("body[data-ready]", state="attached", timeout=20_000)
    page.click("#text")
    return page


def ink(image):
    """Mask of pixels that differ from the background (top-right inner corner)."""
    background = image.getpixel((image.width - 20, image.height // 2))
    flat = Image.new("RGB", image.size, background)
    return ImageChops.difference(image, flat).convert("L").point(lambda v: 255 if v else 0)


def count(mask):
    return mask.histogram()[255]


def compare(shot_a: bytes, shot_b: bytes):
    """(looks the same?, details). Same shapes in the same places, allowing
    anti-aliasing: every differing pixel touches a letter edge in both."""
    a = Image.open(BytesIO(shot_a)).convert("RGB")
    b = Image.open(BytesIO(shot_b)).convert("RGB")
    if a.size != b.size:
        return False, f"sizes differ: {a.size} vs {b.size}"
    differing = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v else 0)
    near_ink_in_both = ImageChops.multiply(
        ink(a).filter(ImageFilter.MaxFilter(3)), ink(b).filter(ImageFilter.MaxFilter(3))
    )
    away_from_edges = count(ImageChops.subtract(differing, near_ink_in_both))
    details = f"{count(differing)} differing pixels, {away_from_edges} away from letter edges"
    return away_from_edges == 0, details


def shot_with_value(page, text):
    page.evaluate("t => { document.getElementById('text').value = t; }", text)
    return page.locator("#text").screenshot()


def test_text_area_uses_the_ht_font(writer):
    """AC-19."""
    family = writer.eval_on_selector("#text", "t => getComputedStyle(t).fontFamily")
    assert family.replace('"', "").startswith("HandtypingWriter")
    assert writer.evaluate("() => document.fonts.check('1em \"HandtypingWriter\"')")


def test_typed_text_looks_like_plain_text(writer):
    """AC-22."""
    for i, ch in enumerate(TEXT):
        writer.clock.run_for([0, 30, 70, 160, 420, 990][i % 6])  # many different versions
        writer.keyboard.insert_text(ch)
    encoded = writer.input_value("#text")
    assert encoded != TEXT and len(set(encoded)) > 20  # really encoded, many versions
    writer.evaluate("() => document.activeElement.blur()")
    typed_shot = writer.locator("#text").screenshot()
    plain_shot = shot_with_value(writer, TEXT)

    same, details = compare(typed_shot, plain_shot)
    assert same, details


def test_comparison_catches_a_wrong_letter(writer):
    """Control: the comparison isn't so lenient that a different text passes."""
    writer.evaluate("() => document.activeElement.blur()")
    plain_shot = shot_with_value(writer, TEXT)
    lookalikes = [("Köln", "Koln"), ("café", "cafe"), ("ß", "B"), ("0123", "O123"), (",", "."), ("fi", "fl")]
    for wrong in [TEXT.replace(a, b, 1) for a, b in lookalikes] + [" " + TEXT]:
        same, details = compare(shot_with_value(writer, wrong), plain_shot)
        assert not same, f"{wrong!r} passed: {details}"
