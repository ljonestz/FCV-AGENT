"""Regression tests for the 2026-12-30 ITS QA parity & robustness batch."""

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app
import fcv_docx_style
import fcv_snapshot_rules
import review_stage
from sector_lenses import climate_verified_runtime


def test_clean_concise_paragraphs_strips_markdown_bold():
    raw = [
        "**First sentence bold.** Second sentence with **nested** emphasis.",
        "__Another bold lead.__ Trailing stray ** token.",
    ]
    cleaned = app._clean_concise_paragraphs(raw, 2)
    assert cleaned == [
        "First sentence bold. Second sentence with nested emphasis.",
        "Another bold lead. Trailing stray  token.",
    ]
    assert all("**" not in p and "__" not in p for p in cleaned)


def test_normalize_concise_readout_supplies_defaults_only_for_standard_route():
    base = {
        "headline": "Design fits context well, with two open safeguards.",
        "overview": " ".join(["Project design faces concrete delivery and inclusion risks."] * 10),
        "strengths": [{"title": "Targeting", "text": "Focuses on lagging districts."}],
        "summary": [
            "**Project fits context.** Good targeting.",
            "**Open risk.** Add safeguards. Before appraisal, the team can update the manual.",
        ],
    }
    # Strict/non-standard keeps rejecting missing bridges (preserves existing contract).
    assert app._normalize_concise_readout(base, allow_standard=False) is None
    # Standard route supplies safe defaults and strips bold from summary.
    out = app._normalize_concise_readout(base, allow_standard=True)
    assert out is not None
    assert out["strengths_transition"]
    assert out["priorities_transition"]
    assert out["closing"]
    assert all("**" not in p for p in out["summary"])


def test_extract_priorities_logs_concise_reject_reason(caplog):
    payload = {
        "fcv_rating": "Adequate",
        "fcv_responsiveness_rating": "Low",
        "sensitivity_summary": "Recognizes risks.",
        "responsiveness_summary": "Scoped modestly.",
        "risk_exposure": {"risks_to": "Conflict.", "risks_from": "Exclusion."},
        "priorities": [
            {
                "number": 1,
                "title": "Priority 1 - Set rules",
                "dimension": "Inclusion",
                "tag": "[S]",
                "risk_level": "High",
                "the_gap": "No rule.",
                "why_it_matters": "Exclusion risk.",
                "recommendation": "Add rule.",
            }
        ],
    }
    wrapped = "Narrative.\n%%%JSON_START%%%\n" + json.dumps(payload) + "\n%%%JSON_END%%%"
    with caplog.at_level("WARNING"):
        res = app.extract_priorities(wrapped)
    assert res["concise_readout"] is None
    assert any("concise_reject_reason=" in rec.message for rec in caplog.records)
    assert any("missing_project_cycle" in rec.message for rec in caplog.records)
    assert any("readout_invalid_or_missing" in rec.message for rec in caplog.records)


def test_dd_checklist_suppresses_and_strips_phantom_priority_refs_when_zero():
    prompt_zero = review_stage.checklist_prompt_block("key", is_climate=True, has_priorities=False)
    assert "(Priorities 1 and 3)" not in prompt_zero
    assert "do NOT cite priority numbers" in prompt_zero

    climate_prompt_zero = review_stage.climate_checklist_prompt("key", {"priorities": []}, has_priorities=False)
    assert "(Priorities 1 and 3)" not in climate_prompt_zero

    raw_rows = [
        {
            "question_id": "context_key",
            "read": "partly",
            "shows": "Context notes appear in Section 01.",
            "missing": "No site-level conflict screen.",
            "check": "Confirm applicability (Priorities 1 and 2).",
        }
    ]
    rows_zero = review_stage.normalize_dd_checklist(raw_rows, "key", priority_count=0)
    assert len(rows_zero) == 1
    assert "Priorities 1 and 2" not in rows_zero[0]["check"]
    assert "Priorities 1 and 2" not in rows_zero[0]["note"]
    assert rows_zero[0]["check"].endswith("applicability.")

    rows_with_p = review_stage.normalize_dd_checklist(raw_rows, "key", priority_count=3)
    assert "(Priorities 1 and 2)" in rows_with_p[0]["check"]


def test_regional_mpa_country_scope_detects_comesa_and_esa():
    text = (
        "PROJECT APPRAISAL DOCUMENT FOR A PROPOSED GRANT TO THE COMMON MARKET FOR "
        "EASTERN AND SOUTHERN AFRICA (COMESA) AND RWANDA UNDER THE MULTIPHASE "
        "PROGRAMMATIC APPROACH (MPA)."
    )
    parts = [{"name": "MPA_Regional_ESA_ASCENT_PAD.pdf", "label": "PROJECT DOCUMENT", "raw_text": text}]
    prepared = climate_verified_runtime.prepare_verified_sources(parts)
    op_ctx = climate_verified_runtime.resolve_verified_operation_context(prepared)
    assert op_ctx.is_mpa is True
    assert op_ctx.country_scope == "multi"
    assert "MULTI_COUNTRY_BANK_WITHHELD" in op_ctx.warning_codes


def test_single_country_africa_pad_not_flagged_as_multi_country():
    text = (
        "PROJECT APPRAISAL DOCUMENT FOR A PROPOSED CREDIT TO THE REPUBLIC OF KENYA. "
        "Region: Eastern and Southern Africa. The country participates in COMESA trade dialogues."
    )
    parts = [{"name": "Kenya_Transport_PAD.pdf", "label": "PROJECT DOCUMENT", "raw_text": text}]
    prepared = climate_verified_runtime.prepare_verified_sources(parts)
    op_ctx = climate_verified_runtime.resolve_verified_operation_context(prepared)
    assert op_ctx.is_mpa is False
    assert op_ctx.country_scope == "single"
    assert "MULTI_COUNTRY_BANK_WITHHELD" not in op_ctx.warning_codes


def test_single_country_mpa_phase_with_regional_staff_titles_stays_single():
    # Red-team 2026-12-31: every PAD cover lists "Regional Vice President" and
    # "Regional Director"; a single-country MPA phase must keep its country bank.
    text = (
        "PROGRAM APPRAISAL DOCUMENT ON A PROPOSED CREDIT TO THE REPUBLIC OF DJIBOUTI FOR THE "
        "ECONOMIC DIVERSIFICATION PROGRAM USING THE MULTIPHASE PROGRAMMATIC APPROACH. "
        "Regional Vice President: A. Regional Director: B. The program is the first phase of "
        "the MPA. COMESA Common Market for Eastern and Southern Africa."
    )
    parts = [{"name": "Djibouti_EconDiv_PAD.pdf", "label": "PROJECT DOCUMENT", "raw_text": text}]
    prepared = climate_verified_runtime.prepare_verified_sources(parts)
    op_ctx = climate_verified_runtime.resolve_verified_operation_context(prepared)
    assert op_ctx.is_mpa is True
    assert op_ctx.country_scope == "single"
    assert "MULTI_COUNTRY_BANK_WITHHELD" not in op_ctx.warning_codes


def test_regional_mpa_with_regional_framing_stays_multi():
    text = (
        "PROJECT APPRAISAL DOCUMENT FOR THE FOOD SYSTEMS RESILIENCE PROGRAM FOR WESTERN AND "
        "CENTRAL AFRICA, PHASE 2, USING THE MULTIPHASE PROGRAMMATIC APPROACH. Regional Vice "
        "President: A. The regional program finances regional public goods across the region."
    )
    parts = [{"name": "FSRP_Phase2_PAD.pdf", "label": "PROJECT DOCUMENT", "raw_text": text}]
    prepared = climate_verified_runtime.prepare_verified_sources(parts)
    op_ctx = climate_verified_runtime.resolve_verified_operation_context(prepared)
    assert op_ctx.is_mpa is True
    assert op_ctx.country_scope == "multi"


def test_dd_prompt_includes_fcv_glossary_badge_alignment_and_td_trigger_guard():
    td_prompt = review_stage.checklist_prompt_block("td", is_climate=False, has_priorities=True)
    assert "RRA = Risk and Resilience Assessment" in td_prompt
    assert "SORT = Systematic Operations Risk-Rating Tool" in td_prompt
    assert "phase-transition triggers" in td_prompt
    assert "do not use read='largely'" in td_prompt


def test_fcv_docx_style_sets_arial_on_normal_and_list_bullet():
    from docx import Document
    from docx.oxml.ns import qn

    report = fcv_docx_style.Report(Document(), {"title": "Test", "running_label": "Test", "classification": "Public"})
    for style_name in ("Normal", "List Bullet"):
        rf = report.doc.styles[style_name].element.rPr.find(qn("w:rFonts"))
        assert rf is not None
        assert rf.get(qn("w:ascii")) == "Arial"
        assert rf.get(qn("w:hAnsi")) == "Arial"
        assert rf.get(qn("w:asciiTheme")) is None
        assert rf.get(qn("w:hAnsiTheme")) is None


def test_snapshot_rules_ban_echoed_openers_and_meta_language():
    for block in (
        fcv_snapshot_rules.SNAPSHOT_RULES,
        fcv_snapshot_rules.NORMAL_SUMMARY_RULES,
        fcv_snapshot_rules.CLIMATE_SUMMARY_RULES,
    ):
        assert "The decisive gap is..." in block
        assert "credited fairly" in block


def test_fcv_readout_js_strips_bold_in_snapshot_and_score_tile():
    js = (ROOT / "static" / "fcv_readout.js").read_text(encoding="utf-8")
    assert "takeSentences(stripBold(t), 1)" in js
    assert "esc(stripBold(x.head))" in js
    assert "esc(stripBold(t.overview))" in js
    assert "stripBold(String(t.summary || ''))" in js


def test_dd_checklist_prose_prompt_normalizer_and_word_rows():
    prompt = review_stage.checklist_prompt_block("key", is_climate=False, has_priorities=True)
    assert '"note":' in prompt
    assert "Do NOT use 'Shows:', 'Missing:', or 'To check:' labels" in prompt
    assert review_stage._NOTE_MAX_CHARS >= 650

    prose_raw = [{
        "question_id": "context_key",
        "read": "partly",
        "note": "The PAD maps key drivers in Section II, though actor-level analysis was not found in the documents supplied. Before Decision Review, the team could confirm local coordination risks (Priorities 1 and 2).",
    }]
    prose_rows = review_stage.normalize_dd_checklist(prose_raw, "key", priority_count=3)
    assert len(prose_rows) == 1
    assert prose_rows[0]["read_label"] == "Partly addressed"
    assert "shows" not in prose_rows[0]
    assert "(Priorities 1 and 2)" in prose_rows[0]["note"]
    word = review_stage.checklist_word_rows(prose_rows)
    assert word[0][2].startswith("Indicative read: Partly addressed\nThe PAD maps")

    # Zero-priority run strips phantom refs from prose notes too.
    prose_zero = review_stage.normalize_dd_checklist(prose_raw, "key", priority_count=0)
    assert "Priorities 1 and 2" not in prose_zero[0]["note"]

    # Legacy structured rows remain backwards compatible.
    legacy_rows = review_stage.normalize_dd_checklist([{
        "question_id": "context_key",
        "read": "partly",
        "shows": "PAD Section II.",
        "missing": "No site screen.",
        "check": "Confirm applicability.",
    }], "key", priority_count=2)
    assert legacy_rows[0]["shows"] == "PAD Section II."
    assert "Shows: PAD Section II." in review_stage.checklist_word_rows(legacy_rows)[0][2]


def test_readout_dd_collapsed_last_and_merged_additional_checks():
    import subprocess

    script = r"""
const FR = require('./static/fcv_readout.js');
const esc = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const k = FR.create({ esc, md: s => esc(s), boldFirst: s => esc(s) });
const dd = {
  dd_checklist_column: 'Appraisal / Decision Review',
  dd_checklist_intro: 'Intro text.',
  dd_checklist_read_definitions: 'Defs.',
  dd_checklist: [{
    question_id: 'context_key',
    element: 'Country context and FCV risks',
    question: 'Does the operation respond to context?',
    read: 'partly',
    read_label: 'Partly addressed',
    note: 'The PAD notes fragility drivers but omits site-level sequencing.'
  }],
  watch_list: [{ label: 'Access (ISR)', text: 'Watch access. Update monthly.' }]
};
const normal = k.renderNormal({
  stage3Markdown: '',
  sensitivitySummary: 'Adequate.',
  responsivenessSummary: 'Low.',
  riskExposure: { risks_to: 'Conflict.', risks_from: 'Exclusion.' },
  priorities: [{ title: 'Set rules', risk_level: 'High', fcv_dimension: 'Inclusion', the_gap: 'Gap.', why_it_matters: 'Why.', actions: [] }],
  watchHtml: '<p>Monitor security quarterly.</p>',
  sectorProvenance: 'Sector mechanism lens checked.',
  sectorAdditional: [{ text: 'Check route extortion.', page_ref: 'PAD para 58', sources: ['WB Road Paper'] }],
  docChecks: [{ finding: 'Beneficiary count differs.', whyItMatters: 'Baseline mismatch.', where: 'Section II vs Annex 1' }],
  ddChecklist: dd,
});
const ddPos = normal.indexOf('Due-Diligence Checklist');
const watchPos = normal.indexOf('Watch List for Supervision');
const addPos = normal.indexOf('Additional Checks and Considerations');
if (!(watchPos > 0 && addPos > watchPos && ddPos > addPos)) {
  throw new Error(`Normal order wrong: watch=${watchPos}, add=${addPos}, dd=${ddPos}`);
}
const ddSec = normal.slice(normal.indexOf('class="fr-section fr-dd"'));
if (ddSec.includes('<details class="fr-disc" open')) {
  throw new Error('Normal DD checklist should be collapsed by default');
}
if (ddSec.includes('<strong>Shows:</strong>')) {
  throw new Error('Prose DD row should not render Shows: label');
}
if (!ddSec.includes('1 partly')) {
  throw new Error('Normal DD checklist collapsed header missing verdict count summary');
}
const addSec = normal.slice(normal.indexOf('class="fr-section fr-additional-checks"'), normal.indexOf('class="fr-section fr-dd"'));
if (addSec.includes('<details class="fr-disc" open')) {
  throw new Error('Merged Additional Checks should be collapsed by default');
}
if (!addSec.includes('Additional checks and considerations · 1 sector point · 1 document check (2)') || !addSec.includes('Check route extortion.') || !addSec.includes('Beneficiary count differs.')) {
  throw new Error('Merged Additional Checks missing items, breakdown, or count');
}
const climate = k.renderClimate({
  reader_contract: 'final-reader-v1',
  summary_overview_status: 'generated',
  summary_overview: ['Context line.'],
  priorities: [{ rank: 1, title: 'Water access', confidence: 'medium', narrative: 'Protect access.' }],
  judgments: [],
}, {
  ddChecklist: dd,
  docChecks: [{ finding: 'Table mismatch.', why_it_matters: 'Verify totals.', where: 'Annex 2' }],
});
const cWatch = climate.indexOf('Watch List for Supervision');
const cAdd = climate.indexOf('Additional Checks and Considerations');
const cDd = climate.indexOf('Due-Diligence Checklist');
if (!(cWatch > 0 && cAdd > cWatch && cDd > cAdd)) {
  throw new Error(`Climate order wrong: watch=${cWatch}, add=${cAdd}, dd=${cDd}`);
}
const cDdSec = climate.slice(climate.indexOf('class="fr-section fr-dd"'));
if (cDdSec.includes('<details class="fr-disc" open')) {
  throw new Error('Climate DD checklist should be collapsed by default');
}
console.log('OK');
"""
    proc = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
