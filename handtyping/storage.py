"""Keep every generated font and mapping, with an ID and timestamp.

Layout: <root>/<id>/
    <PostScriptName>.ttf            the output font
    <PostScriptName>.mapping.json   the mapping file
    metadata.json                   id, created, file names, font names

A result is written to a hidden temporary folder and renamed into place
when complete, so a failure never leaves a partial result behind.
"""

import json
import os
import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from handtyping.build import BuildResult
from handtyping.mapping import mapping_json

_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]")
_TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True)
class StoredResult:
    id: str
    created: datetime
    font_filename: str
    mapping_filename: str
    original_name: str
    output_name: str


class ResultStore:
    def __init__(self, root: Path):
        # Absolute, so a relative folder means "relative to where the server
        # was started" everywhere (Flask would otherwise resolve file paths
        # relative to its own package folder).
        self.root = Path(root).resolve()

    def save(self, result: BuildResult) -> StoredResult:
        result_id = uuid.uuid4().hex
        created = datetime.now(timezone.utc).replace(microsecond=0)
        stem = _UNSAFE_FILENAME_CHARS.sub("", result.postscript_name) or "font"
        stored = StoredResult(
            id=result_id,
            created=created,
            font_filename=f"{stem}.ttf",
            mapping_filename=f"{stem}.mapping.json",
            original_name=result.original_name,
            output_name=result.output_name,
        )
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.root / f".tmp-{result_id}"
        try:
            tmp.mkdir()
            (tmp / stored.font_filename).write_bytes(result.font_bytes)
            (tmp / stored.mapping_filename).write_text(
                mapping_json(result, result_id, created), encoding="utf-8"
            )
            (tmp / "metadata.json").write_text(json.dumps(_metadata(stored), indent=1))
            os.rename(tmp, self.root / result_id)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return stored

    def get(self, result_id: str) -> StoredResult | None:
        if not _ID_PATTERN.match(result_id):
            return None
        meta_path = self.root / result_id / "metadata.json"
        if not meta_path.is_file():
            return None
        meta = json.loads(meta_path.read_text())
        return StoredResult(
            id=meta["id"],
            created=datetime.strptime(meta["created"], _TIME_FORMAT).replace(tzinfo=timezone.utc),
            font_filename=meta["font_file"],
            mapping_filename=meta["mapping_file"],
            original_name=meta["original_name"],
            output_name=meta["output_name"],
        )

    def font_path(self, result_id: str) -> Path:
        return self.root / result_id / self.get(result_id).font_filename

    def mapping_path(self, result_id: str) -> Path:
        return self.root / result_id / self.get(result_id).mapping_filename


def _metadata(stored: StoredResult) -> dict:
    return {
        "id": stored.id,
        "created": stored.created.strftime(_TIME_FORMAT),
        "font_file": stored.font_filename,
        "mapping_file": stored.mapping_filename,
        "original_name": stored.original_name,
        "output_name": stored.output_name,
    }
