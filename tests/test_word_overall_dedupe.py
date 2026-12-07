"""Word 01 drops risk-exposure and S/R sub-blocks the model repeats inside the Executive Summary."""
import app

NARR = """## Executive Summary
Opening line.
### Operational context
Context text.
### FCV Risk Exposure
Risks to project: repeated.
### FCV Sensitivity Summary
Repeated sensitivity.
### Strengths
Strength text.
### Gaps
Gap text.
## FCV Risk Exposure
### Risks to the project
Kept here.
"""


def test_overall_repeats_dropped_but_section_02_kept():
    out = app.normal_word_narrative(NARR)
    assert "Risks to project: repeated." not in out
    assert "Repeated sensitivity." not in out
    assert "Context text." in out and "Strength text." in out and "### Potential gaps" in out
    assert "## FCV Risk Exposure" in out and "Kept here." in out
