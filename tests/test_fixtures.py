"""Step 0: the test fonts themselves are what the other tests assume."""

from tests.fonts import MAIN_CMAP, build_main_font, build_plain_font


def test_main_font_has_expected_characters():
    font = build_main_font()
    assert font.getBestCmap() == MAIN_CMAP


def test_main_font_umlaut_is_composite():
    font = build_main_font()
    assert font["glyf"]["adieresis"].isComposite()


def test_main_font_has_ligature_features():
    font = build_main_font()
    tags = {rec.FeatureTag for rec in font["GSUB"].table.FeatureList.FeatureRecord}
    assert {"liga", "dlig", "salt"} <= tags
    assert "kern" in {r.FeatureTag for r in font["GPOS"].table.FeatureList.FeatureRecord}


def test_plain_font_size():
    font = build_plain_font(10)
    assert len(font.getBestCmap()) == 10


def test_main_font_names():
    name = build_main_font()["name"]
    assert name.getDebugName(1) == "Testfont"
    assert name.getDebugName(4) == "Testfont Regular"
    assert name.getDebugName(6) == "Testfont-Regular"
