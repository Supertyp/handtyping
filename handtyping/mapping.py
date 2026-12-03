"""The mapping file: which PUA code points display which text.

Layout (JSON, UTF-8):

    {
      "format_version": 1,
      "id": "…",
      "created": "2026-12-03T10:30:00Z",
      "font": {"original_name": "Roboto", "output_name": "Roboto HT"},
      "copies_per_unit": 20,
      "units": [
        {"text": "ä", "codepoints": ["U+E4A1", "U+F0012", …]},
        {"text": "ffi", "codepoints": […]}
      ]
    }

Units list characters in code point order, then ligatures in text order.
"""

import json
from datetime import datetime, timezone

from handtyping.build import BuildResult
from handtyping.copies import COPIES_PER_UNIT

MAPPING_FORMAT_VERSION = 1


def mapping_json(result: BuildResult, result_id: str, created: datetime) -> str:
    doc = {
        "format_version": MAPPING_FORMAT_VERSION,
        "id": result_id,
        "created": created.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "font": {
            "original_name": result.original_name,
            "output_name": result.output_name,
        },
        "copies_per_unit": COPIES_PER_UNIT,
        "units": [
            {"text": text, "codepoints": [f"U+{cp:04X}" for cp in codepoints]}
            for text, codepoints in result.mapping.items()
        ],
    }
    return json.dumps(doc, ensure_ascii=False, indent=1)
