"""Step 6: storing results (AC-13, AC-14, AC-15)."""

import json
from io import BytesIO

import pytest
from fontTools.ttLib import TTFont

from handtyping.errors import FontRejected
from handtyping.service import process
from handtyping.storage import ResultStore
from tests import fonts


@pytest.fixture
def store(tmp_path):
    return ResultStore(tmp_path / "storage")


@pytest.fixture
def upload():
    return fonts.to_bytes(fonts.build_main_font())


def test_result_is_stored_with_id_and_timestamp(store, upload):
    stored = process(upload, store)
    folder = store.root / stored.id
    assert sorted(p.name for p in folder.iterdir()) == sorted(
        ["TestfontHT-Regular.ttf", "TestfontHT-Regular.mapping.json", "metadata.json"]
    )
    meta = json.loads((folder / "metadata.json").read_text())
    assert meta["id"] == stored.id
    assert meta["created"] == stored.created.strftime("%Y-%m-%dT%H:%M:%SZ")
    mapping = json.loads((folder / stored.mapping_filename).read_text(encoding="utf-8"))
    assert (mapping["id"], mapping["created"]) == (meta["id"], meta["created"])


def test_stored_font_is_the_output_font(store, upload):
    stored = process(upload, store)
    font = TTFont(BytesIO(store.font_path(stored.id).read_bytes()))
    assert font["name"].getDebugName(1) == "Testfont HT"


def test_original_upload_is_not_stored(store, upload):
    process(upload, store)
    for path in store.root.rglob("*"):
        if path.is_file():
            assert path.read_bytes() != upload


def test_each_run_gets_its_own_id(store, upload):
    assert process(upload, store).id != process(upload, store).id
    assert len(list(store.root.iterdir())) == 2


def test_lookup_by_id(store, upload):
    stored = process(upload, store)
    assert store.get(stored.id) == stored
    assert store.get("0" * 32) is None
    assert store.get("../../etc") is None


BAD_UPLOADS = {
    "garbage": lambda: b"not a font",
    "otf": fonts.build_otf_bytes,
    "woff": fonts.build_woff_bytes,
    "ttc": fonts.build_ttc_bytes,
    "variable": fonts.build_variable_bytes,
    "no characters": fonts.build_empty_cmap_bytes,
    "too large": lambda: fonts.to_bytes(fonts.build_plain_font(3300)),
}


@pytest.mark.parametrize("kind", BAD_UPLOADS)
def test_nothing_stored_on_failure(store, kind):
    with pytest.raises(FontRejected):
        process(BAD_UPLOADS[kind](), store)
    assert not store.root.exists() or list(store.root.iterdir()) == []
