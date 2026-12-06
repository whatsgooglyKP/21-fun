import subprocess
import sys
from pathlib import Path

from tests.conftest import ROOT


def test_swipe_logic_node():
    script = ROOT / "tests" / "test_swipe.js"
    r = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ok" in r.stdout
