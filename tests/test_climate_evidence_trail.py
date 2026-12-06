from __future__ import annotations

from sector_lenses.climate_verified_render import build_evidence_trail


def _assessment():
    return {
        "bank_release_id": "ssd-2026.08",
        "evidence_status": "preview; not approved",
        "manifest": {"live_research_count": 2},
        "facts": [
            {"claim_id": "PF-1", "subject": "The project", "predicate": "targets",
             "object": "flood-prone fisheries", "supporting_excerpt": "excerpt"},
            {"claim_id": "PF-9", "subject": "unused", "predicate": "x", "object": "y",
             "supporting_excerpt": "not cited"},
        ],
        "analysis": {
            "existing_responses": [
                {"response_id": "ER-1", "description": "Flood-resilient standards mandated."}],
            "pathways": [
                {"pathway_id": "PW-1", "direction": "climate_to_fcv",
                 "chain": ["flood displacement", "tenure disruption", "resource conflict"],
                 "project_anchor_ids": ["PF-1"]}],
            "residual_gaps": [
                {"gap_id": "RG-1", "statement": "Adaptive triggers not specified."}],
        },
        "judgments": {
            "relevance": {"value": "high", "evidence_ids": ["PF-1", "PW-1"], "rationale": "r"},
            "sensitivity": {"value": "moderate", "evidence_ids": ["RG-1"], "rationale": "r"},
        },
        "priorities": [
            {"recommendation_id": "REC-1", "project_anchor_ids": ["PF-1"],
             "pathway_ids": ["PW-1"], "existing_response_ids": ["ER-1"],
             "residual_gap_ids": ["RG-1"], "instrument_claim_ids": []}],
        "recommendation_diagnostics": {
            "raw_candidate_count": 3, "admitted_count": 3, "final_priority_count": 3,
            "reviewer_verdict": "not_invoked"},
    }


def test_evidence_trail_projects_methodology_pathways_key_diagnostics():
    t = build_evidence_trail(_assessment())
    assert t["methodology_note"] and isinstance(t["methodology_note"], str)
    assert len(t["pathways"]) == 1
    p = t["pathways"][0]
    assert p["direction_label"] == "Climate -> FCV"
    assert "flood displacement" in p["chain_prose"] and "resource conflict" in p["chain_prose"]
    key = {e["id"]: e for e in t["evidence_key"]}
    assert set(key) == {"PF-1", "PW-1", "RG-1", "ER-1"}
    assert "flood-prone fisheries" in key["PF-1"]["text"]
    assert key["RG-1"]["text"] == "Adaptive triggers not specified."
    assert key["ER-1"]["text"] == "Flood-resilient standards mandated."
    assert "PF-9" not in key
    d = t["diagnostics"]
    assert d["candidate_count"] == 3 and d["final_count"] == 3
    assert d["reviewer_verdict"] == "not_invoked"
    assert d["live_research_count"] == 2
    assert d["bank_release"] == "ssd-2026.08"


def test_unresolvable_cited_id_gets_neutral_label():
    a = _assessment()
    a["judgments"]["relevance"]["evidence_ids"] = ["PF-1", "CE-LIVE-7"]
    t = build_evidence_trail(a)
    key = {e["id"]: e for e in t["evidence_key"]}
    assert "CE-LIVE-7" in key
    assert key["CE-LIVE-7"]["type_label"].lower().startswith("live") or \
           "not resolved" in key["CE-LIVE-7"]["text"].lower()


def test_chain_prose_keeps_all_elements_when_more_than_three():
    from sector_lenses.climate_verified_render import _chain_prose
    out = _chain_prose(["pressure", "mid1", "mid2", "consequence"])
    assert "pressure" in out and "mid1" in out and "mid2" in out
    assert out.rstrip(".").endswith("consequence")


def test_chain_prose_handles_short_and_nonstring_chains():
    from sector_lenses.climate_verified_render import _chain_prose
    short = _chain_prose(["a", "b"])
    assert "a" in short and "b" in short and short.endswith(".")
    # None / non-string elements are tolerated (dropped), no crash
    mixed = _chain_prose(["a", None, "c", "d"])
    assert mixed.endswith(".") and "a" in mixed


from io import BytesIO

from docx import Document

from sector_lenses.climate_verified_render import (
    attach_provenance,
    build_reader_model,
    render_reader_html,
    validate_reader_model,
    write_reader_docx,
)
from tests.test_climate_verified_render import _assessment as _reader_assessment


def test_attach_provenance_is_additive_and_non_gating():
    model = build_reader_model(_reader_assessment())
    before = validate_reader_model(model)
    raw = _assessment()  # from this test module: has analysis/facts/diagnostics
    attach_provenance(model, raw)
    assert "evidence_trail" in model and "sources" in model
    assert model["evidence_trail"]["pathways"]  # projected
    assert len(model["sources"]) >= 5
    assert all("title" in s for s in model["sources"])
    assert validate_reader_model(model) == before


def _reader_with_trail():
    model = build_reader_model(_reader_assessment())
    attach_provenance(model, _assessment())
    return model


def test_evidence_limitations_project_through_attached_reader_to_html_and_docx():
    model = build_reader_model(_reader_assessment())
    before = validate_reader_model(model)
    raw = _assessment()
    raw["analysis"]["evidence_limitations"] = [
        "The concept note does not include final site designs.",
        "No separate conflict assessment was uploaded.",
    ]

    attach_provenance(model, raw)

    assert validate_reader_model(model) == before
    assert model["evidence_trail"]["limitations"] == (
        "The concept note does not include final site designs. "
        "No separate conflict assessment was uploaded."
    )
    html = render_reader_html(model)
    assert "<h2>Limitations</h2>" not in html
    assert "The concept note does not include final site designs." in html
    assert "No separate conflict assessment was uploaded." in html
    stream = BytesIO()
    write_reader_docx(model, stream)
    stream.seek(0)
    docx_text = "\n".join(p.text for p in Document(stream).paragraphs)
    # Word has no Limitations section any more: limitations reach the reader through the basis line.
    assert "Limitations" not in docx_text
    assert "The concept note does not include final site designs." in docx_text
    assert "No separate conflict assessment was uploaded." in docx_text


def test_limitations_render_without_internal_evidence_or_diagnostics():
    model = _reader_with_trail()
    html = render_reader_html(model)
    assert "<h2>Limitations</h2>" not in html
    assert "climate-basis" in html
    assert "flood-prone fisheries" not in html
    assert "Evidence key" not in html
    assert "Run diagnostics" not in html
    assert "Sources &amp; further reading" not in html
    assert model["sources"]  # Preserved internally for review, not a duplicate catalogue.
    stream = BytesIO()
    write_reader_docx(model, stream)
    stream.seek(0)
    text = "\n".join(p.text for p in Document(stream).paragraphs)
    assert "Limitations" not in text  # Word carries limitations in the basis line instead
    assert "Sources & further reading" not in text
    assert "flood-prone fisheries" not in text
    assert "Evidence key" not in text
    assert "Run diagnostics" not in text


def test_provenance_normalises_em_en_dashes_in_evidence_trail():
    """attach_provenance runs after build_reader_model's scrub, so evidence-trail
    text (model-generated) must still have em/en dashes normalised to ASCII."""
    model = build_reader_model(_reader_assessment())
    raw = _assessment()
    # Inject em/en dashes into model-generated evidence text.
    raw["analysis"]["residual_gaps"][0]["statement"] = (
        "Adaptive triggers — e.g. flood thresholds – not specified."
    )
    raw["facts"][0]["object"] = "flood–prone fisheries"
    attach_provenance(model, raw)
    key = {e["id"]: e for e in model["evidence_trail"]["evidence_key"]}
    for entry in key.values():
        assert "—" not in entry["text"] and "–" not in entry["text"]
    # The RG statement is preserved as prose, just with ASCII hyphens.
    assert "Adaptive triggers" in key["RG-1"]["text"]
    assert "not specified" in key["RG-1"]["text"]


def test_limitations_omit_duplicate_source_descriptions():
    """The reader retains limitations; provenance stays internal."""
    model = _reader_with_trail()
    html = render_reader_html(model)
    stream = BytesIO()
    write_reader_docx(model, stream)
    stream.seek(0)
    docx_text = "\n".join(p.text for p in Document(stream).paragraphs)

    for text in (html, docx_text):
        # The compact reader omits the detailed pathway appendix.
        assert "short chain from a cause to an effect" not in text
        assert "traced to its source" not in text
        # Duplicate source descriptions do not render in the limitations section.
        assert "do no harm" not in text                       # FCV-Sensitive description
        assert "pathway to peace" not in text                 # Defueling Conflict description
        # Internal name-only sources do not produce another reference catalogue.
        assert "no public link is shown until one is confirmed" not in text
        # Both static HTML export and Word drop the legacy points-to-check section.
        assert "Points to check before the applicable review" not in text
        assert "Review readiness flags for task-team verification" not in text


_CAUTION_SUFFIX = "(caution: outside the standard trusted list)"
_CAUTION_SENTENCE = ("Some live web sources are outside the standard trusted list; "
                     "check them before relying on them.")


def _live_assessment(tier, as_list=False, live_count=1):
    details = [{"id": "s1", "title": "Regional bulletin", "url": "https://x.example/a",
                "publication_date": "2026-01-01", "trust_tier": tier, "source_type": "other"}]
    a = _assessment()
    a["manifest"] = {"live_research_count": live_count}
    a["judgments"]["relevance"]["evidence_ids"] = ["PF-1", "CE-LIVE-x"]
    a["context_evidence"] = [{
        "evidence_id": "CE-LIVE-x", "statement": "Roads are cut by floods.",
        "source_details": details if as_list else tuple(details),
        "evidence_gap": None}]
    return a


def _live_entry(trail):
    return next(e for e in trail["evidence_key"] if e["id"] == "CE-LIVE-x")


def test_caution_live_source_labelled_in_key_and_limitations():
    for as_list in (False, True):
        trail = build_evidence_trail(_live_assessment("caution", as_list))
        text = _live_entry(trail)["text"]
        assert "Roads are cut by floods." in text
        assert "Regional bulletin" in text
        assert text.endswith(_CAUTION_SUFFIX)
        assert _CAUTION_SENTENCE in trail["limitations"]


def test_standard_live_source_has_no_caution_label():
    trail = build_evidence_trail(_live_assessment("standard"))
    text = _live_entry(trail)["text"]
    assert "Regional bulletin" in text
    assert "caution" not in text
    assert _CAUTION_SENTENCE not in trail["limitations"]


def test_live_entry_without_record_keeps_stub():
    a = _live_assessment("caution")
    a["context_evidence"] = []
    assert _live_entry(build_evidence_trail(a))["text"] == (
        "Accepted live-research evidence for this run.")


def test_zero_live_still_leads_limitations():
    trail = build_evidence_trail(_live_assessment("standard", live_count=0))
    assert trail["limitations"].startswith("No live web evidence was included.")
