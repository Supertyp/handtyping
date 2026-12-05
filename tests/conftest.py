"""Shared fixtures."""

import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

from handtyping.build import build_font
from handtyping.mapping import mapping_json
from tests import fonts

# Headless Chromium needs NSS libraries. Without sudo they can be unpacked into
# the user's cache by scripts/fetch-browser-libs.sh; point the browser at them.
_BROWSER_LIBS = Path.home() / ".cache/handtyping-browser-libs/root/usr/lib/x86_64-linux-gnu"
if _BROWSER_LIBS.is_dir():
    os.environ["LD_LIBRARY_PATH"] = os.pathsep.join(
        p for p in (str(_BROWSER_LIBS), os.environ.get("LD_LIBRARY_PATH", "")) if p
    )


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


@pytest.fixture(scope="session")
def live_server(write_dir, tmp_path_factory):
    """The real app, served on a free local port in a background thread."""
    import threading

    from werkzeug.serving import make_server

    from handtyping.web import create_app

    app = create_app(storage_root=tmp_path_factory.mktemp("storage"), write_dir=write_dir)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def decode(write_dir):
    """Turn text-area text into [(character, version)] for encoded characters."""
    import json

    doc = json.loads((write_dir / "TestfontHT-Regular.mapping.json").read_text(encoding="utf-8"))
    reverse = {}
    for unit in doc["units"]:
        if len(unit["text"]) == 1:
            for i, cp in enumerate(unit["codepoints"]):
                reverse[chr(int(cp[2:], 16))] = (unit["text"], i + 1)

    def _decode(text):
        return [reverse[ch] for ch in text if ch in reverse]

    _decode.reverse = reverse
    return _decode


@pytest.fixture(scope="session")
def real_live_server(tmp_path_factory):
    """The app serving an HT font built from the real DejaVu Sans Mono Oblique
    (the same base font as the prototype's test_font/)."""
    import threading

    from werkzeug.serving import make_server

    from handtyping.web import create_app

    folder = tmp_path_factory.mktemp("realwrite") / "test_font"
    folder.mkdir()
    source = Path(__file__).parent / "data" / "DejaVuSansMono-Oblique.ttf"
    result = build_font(source.read_bytes())
    (folder / "DejaVuSansMonoHT-Oblique.ttf").write_bytes(result.font_bytes)
    (folder / "DejaVuSansMonoHT-Oblique.mapping.json").write_text(
        mapping_json(result, "test", datetime.now(timezone.utc)), encoding="utf-8"
    )
    app = create_app(storage_root=tmp_path_factory.mktemp("storage2"), write_dir=folder)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
