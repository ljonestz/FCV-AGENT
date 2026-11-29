"""Deterministic PID country metadata and model response handling."""

from types import SimpleNamespace
from pathlib import Path

import app
from sector_lenses.climate_verified_runtime import prepare_verified_sources, resolve_verified_operation_context


PID = """Project Information Document. Additional Financing. IPF.
Beneficiary Country/Countries
Geographical Identifier
Burundi, Congo, Democratic Republic of
DRC - Angola
Practice Area (Lead)
Transport
"""


def test_pid_beneficiary_field_routes_region_without_model_call():
    assert app.extract_country_name(PID, None) == "Burundi; Congo, Democratic Republic of"
    prepared = prepare_verified_sources([{"label": "PROJECT DOCUMENT", "name": "af.pdf", "raw_text": PID}])
    assert resolve_verified_operation_context(prepared).country_scope == "multi"


def test_pdf_extractor_combined_columns_excludes_geographic_neighbor():
    text = "Beneficiary Country/Countries Geographical Identifier \nBurundi, Congo, Democratic Republic of DRC - Angola \nPractice Area (Lead)"
    assert app.extract_country_name(text, None) == "Burundi; Congo, Democratic Republic of"


def test_comma_inside_country_name_does_not_make_single_country_regional():
    text = PID.replace("Burundi, ", "")
    assert app.extract_country_name(text, None) == "Congo, Democratic Republic of"
    prepared = prepare_verified_sources([{"label": "PROJECT DOCUMENT", "name": "af.pdf", "raw_text": text}])
    assert resolve_verified_operation_context(prepared).country_scope == "single"


def test_context_upload_cannot_establish_beneficiary_scope():
    prepared = prepare_verified_sources([
        {"label": "PROJECT DOCUMENT", "name": "pcn.txt", "raw_text": "IPF. Single-country project."},
        {"label": "CONTEXT DOCUMENT", "name": "pid.txt", "raw_text": PID},
    ])
    assert resolve_verified_operation_context(prepared).country_scope == "single"


def test_explicit_esf_evidence_beyond_front_matter_is_used():
    text = PID + ("General project background. " * 400) + "\nThe Environmental and Social Commitment Plan (ESCP) will be updated."
    prepared = prepare_verified_sources([{"label": "PROJECT DOCUMENT", "name": "af.pdf", "raw_text": text}])
    assert resolve_verified_operation_context(prepared).es_regime == "ESF_ESS1_TO_ESS10"


def test_metadata_helpers_disable_thinking_and_select_text_blocks():
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text="Somalia")])
    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    assert app.extract_country_name("Project narrative", client) == "Somalia"
    assert app.extract_sector_name("Project narrative", client) == "Somalia"
    assert all(call["thinking"] == {"type": "disabled"} for call in calls)
    assert all(call["max_tokens"] >= 128 for call in calls)


def test_preparation_route_banner_is_removed_but_drafting_gate_remains():
    root = Path(app.__file__).parent
    notice = "Preparation route: confirm the OIS date and applicable review; the upload does not establish them."
    browser = (root / "index.html").read_text(encoding="utf-8")
    renderer = (root / "sector_lenses/climate_verified_render.py").read_text(encoding="utf-8")
    assert notice not in browser
    assert notice not in renderer
    assert "withheld_unresolved_route" in browser
    assert "Suggested document wording is not shown because the document type or financing route could not be confirmed reliably." in browser
    assert "withheld_unresolved_route" in renderer
    assert "Suggested document wording is not shown because the " in renderer
    assert "type or financing route could not be confirmed reliably." in renderer


def test_verbose_country_extraction_is_sanitized_for_masthead():
    verbose = (
        "Multiple countries are not explicitly named in this excerpt, but the project covers the "
        "Red Sea and Gulf of Aden region, and the excerpt references Yemen-related context. "
        "The explicit country is not stated in the text provided"
    )
    client = SimpleNamespace(messages=SimpleNamespace(
        create=lambda **_kw: SimpleNamespace(content=[SimpleNamespace(type="text", text=verbose)])
    ))
    assert app.extract_country_name("Regional Red Sea fisheries project", client) == "Multi-country"
    meta = app._word_report_meta({"metadata": {
        "project_file_names": ["ENRM_Yemen_RedSeaFisheries_P178143_PAD_2022.pdf"],
        "country": verbose,
        "document_type": "PAD",
        "instrument": "IPF",
    }})
    assert meta["running_label"] == "Multi-country"
    assert "not explicitly named" not in meta["project_line"]
    unknown_meta = app._word_report_meta({"metadata": {"country": "Unknown", "document_type": "PAD"}})
    assert unknown_meta["running_label"] == ""
    assert "Unknown" not in unknown_meta["project_line"]
