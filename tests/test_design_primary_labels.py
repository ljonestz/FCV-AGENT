"""The design-stage labels the Stage 3 prompt offers must pass the lifecycle check in either slot."""
import pytest

import app


@pytest.mark.parametrize("label", ["Do not defer", "Resolve before the review gate", "Complete in parallel",
                                   "Develop during preparation", "Resolve by Decision Review"])
def test_prompt_design_labels_allowed_as_primary(label):
    cycle = {"primary_label": label, "primary_text": "Commit the analysis in the Program Document.",
             "secondary_label": "Resolve before the review gate", "secondary_text": "Finalise before the review."}
    assert app._normalize_project_cycle_for_document(cycle, "PAD") is not None


@pytest.mark.parametrize("label", ["During implementation", "Next review", "Restructuring"])
def test_mid_cycle_primary_still_rejected_on_design_docs(label):
    cycle = {"primary_label": label, "primary_text": "Track it.", "secondary_label": "", "secondary_text": ""}
    assert app._normalize_project_cycle_for_document(cycle, "PAD") is None
