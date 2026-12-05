"""Classification wiring in the browser: node unit tests plus string wiring checks."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
NODE_TEST = ROOT / "tests" / "test_classification_frontend.js"
FEEDBACK = ROOT / "static" / "fcv_feedback.js"


def html():
    return INDEX.read_text(encoding="utf-8")


def test_node_unit_tests_pass():
    result = subprocess.run(["node", str(NODE_TEST)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "classification frontend ok" in result.stdout


def test_script_and_notice_element_above_upload_zones():
    source = html()
    assert '<script src="static/fcv_classification.js"></script>' in source
    assert source.index("fcv_classification.js") < source.index("fcv_feedback.js")
    assert source.index('id="upload-notice"') < source.index('<div class="upload-zones">')
    assert "applyUploadPolicy(data)" in source and "applyUploadPolicy(null)" in source


def test_upload_confirm_step_and_override_flag():
    source = html()
    assert "confirmClassification(cls, file.name)" in source
    assert "FCVClassification.needsConfirm(cls)" in source
    assert source.count("classification_override") >= 2  # express and run-stage payloads
    assert "FCVClassification.forget(name)" in source


def test_session_state_saved_loaded_and_reset():
    source = html()
    assert "classificationLevel:" in source and "FCVClassification.sessionLevel()" in source
    assert "FCVClassification.setSessionLevel(state.classificationLevel)" in source
    assert "FCVClassification.resetFiles();" in source
    assert "\n    pF=[]" in source.replace("\r\n", "\n")


def test_feedback_problem_form_hint():
    text = FEEDBACK.read_text(encoding="utf-8")
    assert "Please don't paste document text." in text
    assert "PROBLEM_HINT" in text.split("function problemBody")[1].split("function wireForm")[0]


def test_exports_and_copy_carry_label():
    source = html()
    assert "classification_label:" in source and "FCVClassification.currentLabel()" in source
    assert source.count("exportClassificationHtml()") >= 3  # definition plus both HTML branches
    assert "FCVClassification.withLabel(text)" in source and "const text=reportPlainText(html,view);" in source
    assert "FCVClassification.withLabel(el.innerText||'')" in source


def test_classification_hardening_guards_in_index():
    source = html()
    assert "t.value=text;document.body.appendChild(t)" in source
    assert "ev.key==='Escape'" in source
    assert "e.target.result.slice(0, 180000)" in source
    assert "isStillAttached()" in source
    assert source.count("p.classification_level") >= 2
