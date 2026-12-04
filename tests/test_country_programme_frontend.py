"""Frontend wiring and readout provenance tests for Phase 3 programme context."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
READOUT_JS = ROOT / "static" / "fcv_readout.js"


def test_index_wires_programme_context_toggle_and_state():
    source = INDEX.read_text(encoding="utf-8")
    assert 'id="programme-context-opt" class="programme-context-opt" hidden' in source
    assert 'id="include-programme-context" checked' in source
    assert "d.internal_context_enabled===true" in source
    assert "includeProgrammeContextEnabled()" in source
    assert source.count("include_programme_context") >= 2
    assert source.count("p.country_programme_context") >= 2
    assert "countryProgrammeContext: (typeof countryProgrammeContext!=='undefined'?countryProgrammeContext:null)" in source
    assert "programmeContext:(typeof countryProgrammeContext!=='undefined'?countryProgrammeContext:null)" in source


def test_readout_renders_cpf_basis_and_sources_in_node():
    script = f"""
const assert = require('node:assert/strict');
const FcvReadout = require({str(READOUT_JS)!r});

const deps = {{
  esc: s => String(s ?? '').replace(/[&<>\"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',"'":'&#39;'}}[c])),
  md: s => '<p>' + String(s ?? '') + '</p>',
  boldFirst: s => String(s ?? ''),
}};
const api = FcvReadout.create(deps);

const ctx = {{
  cpf_basis: 'Somalia CPF FY24-28 [FY24-28] (2024-01-31)',
  freshness_note: 'Verify latest PLR status.',
  sources: [
    {{ kind: 'cpf', title: 'Somalia CPF FY24-28', url: 'https://documents.worldbank.org/curated/en/123', date: '2024-01-31', project_id: '', is_peer: '' }},
    {{ kind: 'peer_lesson', title: 'IEG FCV Water Lessons', url: 'https://ieg.worldbankgroup.org/eval', date: '2024-11-01', project_id: '', is_peer: '1' }},
  ],
}};

const normalWith = api.renderNormal({{
  stage3Markdown: '### Executive Summary\\nOverview text.',
  fcvRating: 'Adequate',
  fcvResponsivenessRating: 'Low',
  priorities: [],
  fileNames: ['PAD.pdf'],
  researchBrief: '',
  programmeContext: ctx,
}});
assert.ok(normalWith.includes('Country strategy basis: Somalia CPF FY24-28 [FY24-28] (2024-01-31).'));
assert.ok(normalWith.includes('World Bank country programme &amp; portfolio context'));
assert.ok(normalWith.includes('https://documents.worldbank.org/curated/en/123'));
assert.ok(normalWith.includes('Peer FCV lesson (illustrative only)'));

const normalWithout = api.renderNormal({{
  stage3Markdown: '### Executive Summary\\nOverview text.',
  fcvRating: 'Adequate',
  fcvResponsivenessRating: 'Low',
  priorities: [],
  fileNames: ['PAD.pdf'],
  researchBrief: '',
  programmeContext: null,
}});
assert.ok(!normalWithout.includes('Country strategy basis:'));
assert.ok(!normalWithout.includes('World Bank country programme'));

const climateWith = api.renderClimate({{
  assessment_status: 'complete',
  recommendation_status: 'complete',
  executive_readout: 'Climate overview.',
  evidence_trail: {{ limitations: 'Test limit.' }},
  priorities: [],
}}, {{ fileNames: ['PAD.pdf'], researchBrief: '', programmeContext: ctx }});
assert.ok(climateWith.includes('Country strategy basis: Somalia CPF FY24-28 [FY24-28] (2024-01-31).'));
assert.ok(climateWith.includes('Guidance and sources'));
assert.ok(climateWith.includes('World Bank country programme &amp; portfolio context'));
assert.ok(climateWith.includes('https://documents.worldbank.org/curated/en/123'));
assert.ok(climateWith.includes('Peer FCV lesson (illustrative only)'));
console.log('country programme frontend ok');
"""
    res = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8", check=False)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "country programme frontend ok" in res.stdout
