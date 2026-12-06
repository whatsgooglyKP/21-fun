import subprocess
from pathlib import Path

from tests.conftest import ROOT, speechlike


def test_ingest_trims_and_rejects_wrong_length(tmp_path):
    src = speechlike(tmp_path / "src.wav", seconds=20, f0=110)
    out = tmp_path / "ref.wav"
    script = ROOT / "scripts" / "ingest_reference.py"
    r = subprocess.run([str(ROOT / "venv" / "bin" / "python"), str(script),
                        "--input", str(src), "--start", "2", "--end", "15", "--output", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.exists() and out.stat().st_size > 1000
    bad = subprocess.run([str(ROOT / "venv" / "bin" / "python"), str(script),
                          "--input", str(src), "--start", "0", "--end", "5", "--output", str(tmp_path / "bad.wav")],
                         capture_output=True, text=True)
    assert bad.returncode != 0
    assert "10-21" in bad.stderr
