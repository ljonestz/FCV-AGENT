"""2026-11-27 (owner, parity with the normal route): on the climate route a generated summary's first two
sentences fill the overview box at the top instead of the two Climate-FCV S/R tiles. Fallback or withheld
summaries keep the tiles."""
from io import BytesIO

from docx import Document

from sector_lenses.climate_verified_render import build_reader_model, write_reader_docx
from tests.test_fcv_readout import CLIMATE_READER, climate


def test_climate_browser_overview_renders_snapshot_box_in_01_when_summary_generated():
    reader = dict(CLIMATE_READER, summary_overview=["First sentence here. Second sentence here. Third explains.",
                                                    "The most consequential remaining risk is X."])
    html = climate(reader)
    assert "fr-sc-tile-summary" not in html and "Assessment snapshot" not in html
    section = html[html.index('class="fr-section fr-exec'):]
    assert "Overall Assessment" in section
    assert '<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">Snapshot</div>' in section
    assert "First sentence here." in section and "Third explains." in section
    assert section.index("fr-sc-overview") < section.index("Operational context") < section.index(
        "The most consequential remaining risk is X.")


def test_climate_browser_fallback_summary_shows_no_overview_and_a_basis_note():
    html = climate(dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback"))
    assert "fr-sc-overview" not in html and "fr-sc-tile-summary" not in html
    with_text = climate(dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback",
                             summary_overview=["Fallback text that must not be shown."]))
    assert "Fallback text that must not be shown." not in with_text
    assert "fr-basis" in with_text and "No overall assessment is shown for this run" in with_text


def _docx(model, dd=None):
    stream = BytesIO()
    write_reader_docx(model, stream, dd=dd)
    stream.seek(0)
    doc = Document(stream)
    tables = ["\n".join(c.text for c in t.rows[0].cells) for t in doc.tables]
    return tables, "\n".join(p.text for p in doc.paragraphs), doc


def test_climate_word_overview_renders_blue_snapshot_box_in_01():
    model = build_reader_model({"executive_readout": "", "judgments": {}, "priorities": []})
    model["summary_overview"] = ["Alpha one. Beta two. Gamma three.", "Next paragraph."]
    model["summary_overview_status"] = "generated"
    tables, body, _ = _docx(model)
    assert any(t.startswith("SNAPSHOT\nAlpha one.") for t in tables)
    assert body.index("Overall Assessment") < body.upper().index("OPERATIONAL CONTEXT")
    assert body.upper().index("OPERATIONAL CONTEXT") < body.index("Next paragraph.")

    # When climate_readout.summary is provided, Word uses it inside the Snapshot box.
    dd = {"climate_readout": {"summary": ["Canonical P1. Support.", "Canonical P2. Gap. Action."], "priorities": []}}
    tables_ro, _, doc_ro = _docx(model, dd=dd)
    assert any(t.startswith("SNAPSHOT\nCanonical P1.") and "Canonical P2." in t for t in tables_ro)
    assert not any("Alpha one." in t for t in tables_ro)
    snap_cell = next(t.rows[0].cells[0] for t in doc_ro.tables if t.rows[0].cells[0].text.startswith("SNAPSHOT"))
    assert snap_cell.paragraphs[1].runs[0].bold is True
    assert snap_cell.paragraphs[2].runs[0].bold is True


def test_climate_word_fallback_summary_shows_no_overview():
    model = build_reader_model({"executive_readout": "", "judgments": {}, "priorities": []})
    model["summary_overview"] = ["Fallback text."]
    model["summary_overview_status"] = "fallback"
    tables, body, _ = _docx(model)
    assert not any(t.startswith("SNAPSHOT") for t in tables) and "Fallback text." not in body


def test_climate_word_lifts_verify_notes_out_of_the_overview_into_the_verify_list():
    model = build_reader_model({"executive_readout": "", "judgments": {}, "priorities": []})
    model["summary_overview"] = ["Alpha one. Beta two. Gamma three. [Verify before sharing: Confirm the dates.]",
                                 "Next paragraph."]
    model["summary_overview_status"] = "generated"
    tables, body, _ = _docx(model)
    snap_table = next(t for t in tables if t.startswith("SNAPSHOT"))
    marker = body.casefold().index("points to verify before sharing")
    before, after = body[:marker], body[marker:]
    assert "Alpha one." in snap_table and "[Verify before sharing" not in snap_table and "Confirm the dates" not in snap_table
    assert "[Verify before sharing" not in before and "Confirm the dates" not in before
    assert "Confirm the dates." in after


def test_reader_compiler_prompt_keeps_sum001_and_sum002_to_one_role_each():
    # SUM-001 fills the snapshot box; SUM-002 + SUM-003 carry Operational Context (owner, 2026-11-29).
    from sector_lenses.climate_verified_prompts import build_verified_stage_prompt
    prompt = " ".join(build_verified_stage_prompt("reader_compiler", {}).split())
    assert "write summary paragraph SUM-001 as the SNAPSHOT" in prompt
    assert "Write SUM-002 and SUM-003 as the two connected Operational Context paragraphs" in prompt
    assert "EXEC-strengths" in prompt and "EXEC-gaps" in prompt
    assert "references to the priority actions" in prompt and "caveats" in prompt


def test_climate_executive_strengths_and_gaps_render_in_browser_and_word():
    reader = dict(
        CLIMATE_READER,
        summary_overview=[
            "Snapshot lead. Second sentence.",
            "Country context paragraph one.",
            "Delivery chain paragraph two.",
        ],
        executive_strengths=["Strong siting paired with field verification limits."],
        executive_gaps=["Two material gaps need binding rules before works start."],
    )
    html = climate(reader)
    assert "Strong siting paired with field verification limits." in html
    assert "Two material gaps need binding rules before works start." in html
    assert "Country context paragraph one." in html
    assert "Delivery chain paragraph two." in html

    model = build_reader_model({"executive_readout": "", "judgments": {}, "priorities": []})
    model["summary_overview"] = reader["summary_overview"]
    model["summary_overview_status"] = "generated"
    model["executive_strengths"] = reader["executive_strengths"]
    model["executive_gaps"] = reader["executive_gaps"]
    _, body, _ = _docx(model)
    assert "Strong siting paired with field verification limits." in body
    assert "Two material gaps need binding rules before works start." in body


def test_climate_word_fallback_preserves_all_five_complete_summary_gaps():
    from tests.test_climate_summary_completeness import GAP_TEXTS

    model = build_reader_model({"executive_readout": "", "judgments": {}, "priorities": []})
    model["summary_overview"] = ["A short summary is not shown for this run."]
    model["summary_overview_status"] = "fallback"
    model["summary_gaps"] = [{"gap_id": f"RG-00{i}", "text": text} for i, text in enumerate(GAP_TEXTS, start=1)]
    _, body, _ = _docx(model)
    for text in GAP_TEXTS:
        assert text in body
