"""Step 7: the web page (AC-1, AC-2, AC-13, AC-14, AC-15)."""

import json
import re
from io import BytesIO

import pytest
from fontTools.ttLib import TTFont

from handtyping.web import create_app
from tests import fonts


@pytest.fixture
def app(tmp_path):
    return create_app(storage_root=tmp_path / "storage", max_upload_bytes=2_000_000)


@pytest.fixture
def client(app):
    return app.test_client()


def stored_results(app):
    root = app.config["STORE"].root
    return [] if not root.exists() else list(root.iterdir())


def upload(client, data: bytes, rights=True, filename="Test.ttf"):
    form = {"font": (BytesIO(data), filename)}
    if rights:
        form["rights"] = "yes"
    return client.post("/upload", data=form, content_type="multipart/form-data")


def links(html: str) -> list[str]:
    return re.findall(r'href="(/download/[^"]+)"', html)


def test_upload_page_has_form_with_required_rights_box(client):
    html = client.get("/maker").get_data(as_text=True)
    assert 'action="/upload"' in html
    assert re.search(r'<input[^>]*type="file"[^>]*name="font"[^>]*required', html)
    assert re.search(r'<input[^>]*type="checkbox"[^>]*name="rights"[^>]*required', html)


def test_valid_upload_gives_font_and_mapping_downloads(app, client):
    res = upload(client, fonts.to_bytes(fonts.build_main_font()))
    assert res.status_code == 200
    font_link, mapping_link = links(res.get_data(as_text=True))

    font_res = client.get(font_link)
    assert font_res.status_code == 200
    assert font_res.mimetype == "font/ttf"
    assert 'filename=TestfontHT-Regular.ttf' in font_res.headers["Content-Disposition"]
    font = TTFont(BytesIO(font_res.data))
    assert font["name"].getDebugName(1) == "Testfont HT"

    map_res = client.get(mapping_link)
    assert map_res.status_code == 200
    assert map_res.mimetype == "application/json"
    assert 'filename=TestfontHT-Regular.mapping.json' in map_res.headers["Content-Disposition"]
    mapping = json.loads(map_res.data.decode("utf-8"))
    assert len(mapping["units"]) > 0

    assert len(stored_results(app)) == 1


def test_upload_without_rights_confirmation_is_refused(app, client):
    res = upload(client, fonts.to_bytes(fonts.build_main_font()), rights=False)
    assert res.status_code == 400
    assert "confirm" in res.get_data(as_text=True)
    assert stored_results(app) == []


def test_upload_without_file_is_refused(app, client):
    res = client.post("/upload", data={"rights": "yes"}, content_type="multipart/form-data")
    assert res.status_code == 400
    assert "choose a font file" in res.get_data(as_text=True)
    assert stored_results(app) == []


@pytest.mark.parametrize(
    "data_fn, message",
    [
        (lambda: b"not a font", "not a valid TrueType font"),
        (fonts.build_otf_bytes, "CFF"),
        (fonts.build_variable_bytes, "Variable fonts"),
        (lambda: fonts.to_bytes(fonts.build_plain_font(3300)), "too large"),
    ],
)
def test_rejected_font_shows_message_and_stores_nothing(app, client, data_fn, message):
    res = upload(client, data_fn())
    assert res.status_code == 400
    assert message in res.get_data(as_text=True)
    assert links(res.get_data(as_text=True)) == []
    assert stored_results(app) == []


def test_oversized_upload_is_refused(tmp_path):
    app = create_app(storage_root=tmp_path / "s", max_upload_bytes=1000)
    res = upload(app.test_client(), b"x" * 5000)
    assert res.status_code == 413
    assert "too big" in res.get_data(as_text=True)


def test_downloads_only_work_in_the_uploading_session(app, client):
    res = upload(client, fonts.to_bytes(fonts.build_main_font()))
    font_link, mapping_link = links(res.get_data(as_text=True))
    other = app.test_client()
    assert other.get(font_link).status_code == 404
    assert other.get(mapping_link).status_code == 404


def test_unknown_downloads_are_not_found(client):
    assert client.get("/download/" + "0" * 32 + "/font").status_code == 404
    assert client.get("/download/nonsense/mapping").status_code == 404


def test_downloads_work_with_relative_storage_folder(tmp_path, monkeypatch):
    """The real server uses the relative folder 'storage' (found in manual use)."""
    monkeypatch.chdir(tmp_path)
    app = create_app(storage_root="storage")
    client = app.test_client()
    res = upload(client, fonts.to_bytes(fonts.build_main_font()))
    for link in links(res.get_data(as_text=True)):
        assert client.get(link).status_code == 200
    assert len(list((tmp_path / "storage").iterdir())) == 1
