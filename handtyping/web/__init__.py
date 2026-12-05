"""The local web app: landing page, font maker (Part 1) and writing page (Part 2).

Font maker downloads only work in the browser session that made the upload
(the spec gives users no way to re-download past results).

The writing page uses the one HT font and mapping file in the writing folder
(`test_font/` by default, or HANDTYPING_WRITE_DIR). The folder is checked on
every request, so files can be added without restarting the server.
"""

import json
import os
import secrets
from pathlib import Path

from flask import Flask, abort, render_template, request, send_file, session
from werkzeug.exceptions import RequestEntityTooLarge

from handtyping.errors import FontRejected
from handtyping.service import process
from handtyping.storage import ResultStore

DEFAULT_MAX_UPLOAD_BYTES = 50 * 1024 * 1024
_SESSION_KEY = "results"
_SESSION_LIMIT = 20  # results remembered per browser session


def create_app(
    storage_root: Path | str | None = None,
    max_upload_bytes: int | None = None,
    write_dir: Path | str | None = None,
) -> Flask:
    app = Flask(__name__)
    root = storage_root or os.environ.get("HANDTYPING_STORAGE", "storage")
    app.config["STORE"] = ResultStore(Path(root))
    write_folder = Path(write_dir or os.environ.get("HANDTYPING_WRITE_DIR", "test_font")).resolve()
    app.config["MAX_CONTENT_LENGTH"] = max_upload_bytes or DEFAULT_MAX_UPLOAD_BYTES
    app.secret_key = secrets.token_bytes(32)  # sessions end when the server restarts

    def page(status=200, **context):
        return render_template("page.html", **context), status

    @app.get("/")
    def landing():
        return render_template("landing.html")

    @app.get("/maker")
    def maker():
        return page()

    @app.get("/write")
    def write():
        _, _, problem = _writing_files(write_folder)
        return render_template("write.html", problem=problem)

    @app.get("/write/font")
    def write_font():
        font, _, problem = _writing_files(write_folder)
        if problem:
            abort(404)
        return send_file(font, mimetype="font/ttf")

    @app.get("/write/mapping")
    def write_mapping():
        _, mapping, problem = _writing_files(write_folder)
        if problem:
            abort(404)
        return send_file(mapping, mimetype="application/json")

    @app.post("/upload")
    def upload():
        file = request.files.get("font")
        if file is None or not file.filename:
            return page(400, error="Please choose a font file to upload.")
        if request.form.get("rights") != "yes":
            return page(400, error="Please confirm that you have the right to modify this font.")
        try:
            stored = process(file.read(), app.config["STORE"])
        except FontRejected as rejected:
            return page(400, error=rejected.message)
        ids = [stored.id] + session.get(_SESSION_KEY, [])
        session[_SESSION_KEY] = ids[:_SESSION_LIMIT]
        return page(result=stored)

    @app.get("/download/<result_id>/<kind>")
    def download(result_id, kind):
        store: ResultStore = app.config["STORE"]
        if result_id not in session.get(_SESSION_KEY, []):
            abort(404)
        stored = store.get(result_id)
        if stored is None:
            abort(404)
        if kind == "font":
            return send_file(store.font_path(result_id), mimetype="font/ttf",
                             as_attachment=True, download_name=stored.font_filename)
        if kind == "mapping":
            return send_file(store.mapping_path(result_id), mimetype="application/json",
                             as_attachment=True, download_name=stored.mapping_filename)
        abort(404)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        limit_mb = app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024)
        return page(413, error=f"This file is too big. The limit is {limit_mb:g} MB.")

    return app


_TRUETYPE_SIGNATURES = (b"\x00\x01\x00\x00", b"true")


def _writing_files(folder: Path) -> tuple[Path | None, Path | None, str | None]:
    """Return (font, mapping, None), or (None, None, a message saying what's wrong)."""
    fonts = sorted(folder.glob("*.ttf")) if folder.is_dir() else []
    mappings = sorted(folder.glob("*.mapping.json")) if folder.is_dir() else []
    where = f"in {folder}"
    if not fonts:
        return None, None, f"No font found {where}. Put one HT font (.ttf) and its mapping file (.mapping.json) there."
    if len(fonts) > 1:
        return None, None, f"There is more than one font {where}. Keep exactly one .ttf file there."
    if not mappings:
        return None, None, f"No mapping file found {where}. Put the font's .mapping.json file there."
    if len(mappings) > 1:
        return None, None, f"There is more than one mapping file {where}. Keep exactly one .mapping.json file there."
    with fonts[0].open("rb") as f:
        if f.read(4) not in _TRUETYPE_SIGNATURES:
            return None, None, f"The font file {fonts[0].name} can't be read as a TrueType font."
    try:
        doc = json.loads(mappings[0].read_text(encoding="utf-8"))
        if not isinstance(doc.get("units"), list):
            raise ValueError
    except (ValueError, UnicodeDecodeError, AttributeError):
        return None, None, f"The mapping file {mappings[0].name} can't be read."
    return fonts[0], mappings[0], None
