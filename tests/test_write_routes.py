"""Part 2 step 2: landing page, font maker move, writing page routes (AC-18, AC-19, AC-29)."""

import html as html_lib
import json
import re

import pytest

from handtyping.web import create_app
from tests.conftest import make_write_dir


@pytest.fixture
def client(tmp_path, write_dir):
    return create_app(storage_root=tmp_path / "storage", write_dir=write_dir).test_client()


def test_landing_page_links_to_maker_and_writer(client):
    html = client.get("/").get_data(as_text=True)
    assert 'href="/maker"' in html
    assert 'href="/write"' in html


def test_maker_page_has_upload_form(client):
    html = client.get("/maker").get_data(as_text=True)
    assert 'action="/upload"' in html
    assert 'name="font"' in html


def test_writing_page_has_text_area_in_the_ht_font(client):
    html = client.get("/write").get_data(as_text=True)
    assert re.search(r"<textarea[^>]*id=\"text\"", html)
    assert re.search(r"@font-face\s*{[^}]*url\(\"/write/font\"\)", html)
    assert re.search(r"#text\s*{[^}]*font-family:\s*\"HandtypingWriter\"", html)
    assert 'src="/static/write.js"' in html


def test_font_is_served(client, write_dir):
    res = client.get("/write/font")
    assert res.status_code == 200
    assert res.mimetype == "font/ttf"
    assert res.data == (write_dir / "TestfontHT-Regular.ttf").read_bytes()


def test_mapping_is_served(client, write_dir):
    res = client.get("/write/mapping")
    assert res.status_code == 200
    assert res.mimetype == "application/json"
    expected = json.loads((write_dir / "TestfontHT-Regular.mapping.json").read_text(encoding="utf-8"))
    assert res.get_json() == expected


def writer_with(tmp_path, folder):
    return create_app(storage_root=tmp_path / "storage", write_dir=folder).test_client()


def assert_shows_problem(client, words):
    res = client.get("/write")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "<textarea" not in html
    assert words in html_lib.unescape(html)
    assert client.get("/write/font").status_code == 404
    assert client.get("/write/mapping").status_code == 404


def test_missing_folder_shows_message(tmp_path):
    assert_shows_problem(writer_with(tmp_path, tmp_path / "nowhere"), "No font found")


def test_missing_mapping_shows_message(tmp_path):
    folder = make_write_dir(tmp_path / "f")
    (folder / "TestfontHT-Regular.mapping.json").unlink()
    assert_shows_problem(writer_with(tmp_path, folder), "No mapping file found")


def test_unreadable_mapping_shows_message(tmp_path):
    folder = make_write_dir(tmp_path / "f")
    (folder / "TestfontHT-Regular.mapping.json").write_text("{not json")
    assert_shows_problem(writer_with(tmp_path, folder), "can't be read")


def test_two_fonts_show_message(tmp_path):
    folder = make_write_dir(tmp_path / "f")
    (folder / "Other.ttf").write_bytes(b"x")
    assert_shows_problem(writer_with(tmp_path, folder), "more than one font")


def test_files_picked_up_without_restart(tmp_path):
    folder = tmp_path / "later"
    client = writer_with(tmp_path, folder)
    assert "<textarea" not in client.get("/write").get_data(as_text=True)
    make_write_dir(folder)
    assert "<textarea" in client.get("/write").get_data(as_text=True)


def test_unreadable_font_shows_message(tmp_path):
    folder = make_write_dir(tmp_path / "f")
    (folder / "TestfontHT-Regular.ttf").write_bytes(b"not a font")
    assert_shows_problem(writer_with(tmp_path, folder), "can't be read")
