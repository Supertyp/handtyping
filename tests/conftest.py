"""Shared fixtures."""

from datetime import datetime, timezone

import pytest

from handtyping.build import build_font
from handtyping.mapping import mapping_json
from tests import fonts


def make_write_dir(path):
    """A folder like test_font/: one HT font and its mapping, made by Part 1."""
    result = build_font(fonts.to_bytes(fonts.build_main_font()))
    path.mkdir(parents=True, exist_ok=True)
    (path / "TestfontHT-Regular.ttf").write_bytes(result.font_bytes)
    (path / "TestfontHT-Regular.mapping.json").write_text(
        mapping_json(result, "test", datetime.now(timezone.utc)), encoding="utf-8"
    )
    return path


@pytest.fixture(scope="session")
def write_dir(tmp_path_factory):
    return make_write_dir(tmp_path_factory.mktemp("write") / "test_font")
