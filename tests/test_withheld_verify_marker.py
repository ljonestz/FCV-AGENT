"""The climate reviewer's "Sentence withheld" marker is treated as a reviewer note, never shown inline."""
import shutil
import subprocess
from pathlib import Path

import pytest

from fcv_docx_style import normalize_verify_markers, split_verify_notes

ROOT = Path(__file__).resolve().parents[1]
TEXT = ("Smuggling routes cross the border. "
        "[Sentence withheld. Verify before sharing: the source only describes smuggling as context.]")


def test_split_verify_notes_extracts_withheld_marker():
    clean, notes = split_verify_notes(TEXT)
    assert clean == "Smuggling routes cross the border."
    assert notes == ["[Verify before sharing: Sentence withheld. the source only describes smuggling as context.]"]


def test_plain_marker_unchanged():
    plain = "A. [Verify before sharing: check the figure.]"
    assert normalize_verify_markers(plain) == plain
    assert split_verify_notes(plain) == ("A.", ["[Verify before sharing: check the figure.]"])


def test_browser_regex_matches_withheld_marker():
    js = (ROOT / "static" / "fcv_readout.js").read_text(encoding="utf-8")
    assert r"\[(Sentence withheld\.\s*)?Verify before sharing:" in js
    assert "(m, withheld, note)" in js


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_regex_runtime():
    script = (
        "const RE=/[ \t]*\[(Sentence withheld\.\s*)?Verify before sharing:\s*([^\]]*)\]/gi;"
        f"const t={TEXT!r};let n=[];const o=t.replace(RE,(m,w,x)=>{{n.push((w?'Sentence withheld. ':'')+x);return ''}});"
        "console.log(JSON.stringify([o,n]));"
    )
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert "Smuggling routes cross the border.\"" in out and "Sentence withheld. the source" in out
