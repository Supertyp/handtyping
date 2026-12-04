"""Run the JavaScript unit tests (tests/js/) as part of pytest."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_javascript_unit_tests():
    files = sorted(str(p) for p in (ROOT / "tests" / "js").glob("*.test.js"))
    run = subprocess.run(["node", "--test", *files], cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
