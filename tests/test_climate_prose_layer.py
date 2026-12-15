"""Render-only analytical prose layer for verified Climate-FCV prompts."""
import pytest

from sector_lenses import climate_prose_layer as layer
from sector_lenses.climate_verified_prompts import build_verified_stage_prompt


def _prompt(stage, monkeypatch, style="legacy"):
    monkeypatch.delenv("CLIMATE_PROSE_STYLE", raising=False)
    if style:
        monkeypatch.setenv("CLIMATE_PROSE_STYLE", style)
    return build_verified_stage_prompt(stage, {})


@pytest.mark.parametrize("stage", sorted(layer._REPLACEMENTS))
def test_every_replacement_matches_once_and_applies(stage, monkeypatch):
    legacy = _prompt(stage, monkeypatch)
    for old, _new in layer._REPLACEMENTS[stage]:
        assert legacy.count(old) == 1, old[:60]
    styled = _prompt(stage, monkeypatch, "analytical")
    for old, new in layer._REPLACEMENTS[stage]:
        assert old not in styled and new in styled


def test_on_by_default_and_legacy_switch(monkeypatch):
    assert "READER REGISTER AND WORDING" in _prompt("reader_compiler", monkeypatch, None)
    assert "READER REGISTER AND WORDING" not in _prompt("reader_compiler", monkeypatch, "legacy")
    assert "ordinary words" in _prompt("reader_compiler", monkeypatch, "legacy")


def test_benchmark_refinements_present(monkeypatch):
    p = _prompt("reader_compiler", monkeypatch, None)
    assert "Spell out every acronym on first use" in p
    assert "do not end the Summary with a stock" in p
    assert "placeholder role or office names" in p


def test_reader_layer_bans_internal_terms_and_formula_openers(monkeypatch):
    p = _prompt("reader_compiler", monkeypatch, "analytical")
    assert "READER REGISTER AND WORDING" in p
    assert "accepted priorities, accepted actions" in p
    assert 'The project already builds' in p  # named as a formula to avoid
    # 2026-11-27: the shared snapshot rules replace the "crafted analytical judgment" opener wording.
    assert "SNAPSHOT AND OPENING RULES" in p


def test_fact_checking_contracts_unchanged(monkeypatch):
    # The reviewer and correction prompts are not touched by the layer.
    for stage in ("reader_review", "reader_correction", "conditional_review"):
        assert _prompt(stage, monkeypatch) == _prompt(stage, monkeypatch, "analytical")
    p = _prompt("reader_compiler", monkeypatch, "analytical")
    assert "Add no facts, actors, numbers, dates, authority or commitments." in p
    assert "Keep evidence IDs out of the displayed prose." in p


def test_drafting_voice(monkeypatch):
    p = _prompt("drafting_compiler", monkeypatch, "analytical")
    assert "project document's own voice" in p
    assert "Do not\nturn them into assertions that a PIU will decide" in p


def test_drafting_keeps_proposals_visibly_proposed(monkeypatch):
    p = _prompt("drafting_compiler", monkeypatch, "analytical")
    # 2026-12-04: PAD voice; proposal framing is banned and unevidenced actors and timing stay provisional.
    assert "document's own voice" in p and "'The project proposes to'" in p and "do not give" in p


def test_trailing_review_marker_does_not_make_a_draft_incomplete():
    from sector_lenses.climate_verified_render import drafting_text_complete
    assert drafting_text_complete("The project proposes to report it. [Verify before sharing: check the method.]")
    assert not drafting_text_complete("The project proposes to report it [Verify before sharing: x.]")
    assert not drafting_text_complete("")
