"""The web page: upload a font, download the result.

Downloads only work in the browser session that made the upload (the spec
gives users no way to re-download past results).
"""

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


def create_app(storage_root: Path | str | None = None, max_upload_bytes: int | None = None) -> Flask:
    app = Flask(__name__)
    root = storage_root or os.environ.get("HANDTYPING_STORAGE", "storage")
    app.config["STORE"] = ResultStore(Path(root))
    app.config["MAX_CONTENT_LENGTH"] = max_upload_bytes or DEFAULT_MAX_UPLOAD_BYTES
    app.secret_key = secrets.token_bytes(32)  # sessions end when the server restarts

    def page(status=200, **context):
        return render_template("page.html", **context), status

    @app.get("/")
    def index():
        return page()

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
