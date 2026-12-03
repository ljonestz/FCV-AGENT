"""Feedback pill and results strip: node unit tests plus string wiring checks."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
MODULE = ROOT / "static" / "fcv_feedback.js"
READOUT = ROOT / "static" / "fcv_readout.js"
NODE_TEST = ROOT / "tests" / "test_feedback_frontend.js"


def html():
    return INDEX.read_text(encoding="utf-8")


def js():
    return MODULE.read_text(encoding="utf-8")


def test_node_unit_tests_pass():
    result = subprocess.run(["node", str(NODE_TEST)], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "feedback frontend helpers ok" in result.stdout


def test_script_tag_and_style_block():
    source = html()
    assert '<script src="static/fcv_feedback.js"></script>' in source
    assert source.index("static/fcv_readout.js") < source.index("static/fcv_feedback.js")
    assert '<style id="fcv-feedback-style">' in source
    assert source.count("FCVFeedback.init()") == 1


def test_results_strip_hooked_into_both_paths():
    source = html()
    assert source.count("FCVFeedback.showResultsStrip(") >= 2
    assert "feedbackRunContext('express')" in source
    assert "feedbackRunContext('stepbystep')" in source
    # Express hook sits right after the final renderOut in the express_done branch.
    express = source.index("feedbackRunContext('express')")
    assert "renderOut(3,stageOutputs[3],false)" in source[express - 400:express]
    # Step-by-step hook sits right after renderOut on the stage-done branch.
    step = source.index("feedbackRunContext('stepbystep')")
    assert "renderOut(stage,renderResult,followOn)" in source[step - 400:step]


def test_copy_has_exact_question_labels_and_no_em_dash():
    text = js()
    assert (
        "How useful is the FCV Project Screener in helping you integrate FCV sensitivity "
        "into your operational work?"
    ) in text
    for label in ["Not useful", "Slightly", "Moderately", "Very", "Extremely"]:
        assert "'" + label + "'" in text
    for kind in ["Error or crash", "Output looks wrong", "Slow or stuck", "Download / export", "Other"]:
        assert kind in text
    assert "—" not in text
    css = re.search(r'<style id="fcv-feedback-style">.*?</style>', html(), re.S).group(0)
    assert "—" not in css


def test_relative_urls_and_inline_errors():
    text = js()
    assert "'api/feedback/status'" in text and "'api/feedback'" in text
    assert "'/api/feedback" not in text
    assert 'role="alert"' in text
    assert "Escape" in text


def test_strip_is_a_sibling_after_the_readout_and_not_exported():
    text = js()
    assert "fcv-feedback-strip" in text
    # Mounted after #act-area so it is the last thing on the output page, below the follow-on box.
    assert "getElementById('act-area')" in text and "insertAdjacentElement('afterend'" in text
    assert "Feedback or report a bug</button>" in text
    assert "feedback" not in READOUT.read_text(encoding="utf-8").lower()
    source = html()
    # The strip host is never created inside the readout markup that Copy / Share / Download build.
    assert "fcv-feedback-strip" not in source
    # The pill and strip are hidden from print.
    assert "@media print{.fcv-fb-root,.fcv-fb-strip" in source


def test_strip_cleared_when_ui_cleared():
    assert "FCVFeedback.hideResultsStrip()" in html()
