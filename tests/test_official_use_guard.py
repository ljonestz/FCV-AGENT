"""Guard proof for Official Use documents (phase 2): no document content reaches a query, a log or disk."""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

import pytest

import app
from fcv_external_query import (
    HAZARD_ALLOWLIST,
    SECTOR_ALLOWLIST,
    check_external_query,
    document_grams,
)
from tests.test_classification_gate import express, stub_express

PROJECT_NAME = "Kelmbeke Basin Livelihood Restoration Programme"
P_NUMBER = "P512345"
DISTRICTS = ("Ouaddai Kelmbeke", "Tchoukoutalia Sector")
VILLAGES = ("Ngarmbaye Doudou", "Mbarkoutou Settlement")
AGENCY = "Ministere de la Valorisation des Eaux Pastorales"
STAFF = ("Amadou Zakaria Fofana", "Hortense Belvaux-Diallo")
AMOUNTS = ("USD 48.7 million", "XAF 29,150,000,000", "US$ 3,420,000")

DOC = f"""FOR OFFICIAL USE ONLY
Document of The World Bank
Report No: PAD7788
Project Appraisal Document
{PROJECT_NAME}
Project ID: {P_NUMBER}
Country: Chad
Practice Area (Lead): Water
Implementing agency: {AGENCY}.
The project will be implemented in {DISTRICTS[0]} and {DISTRICTS[1]}, reaching the villages of {VILLAGES[0]} and {VILLAGES[1]}.
Total financing is {AMOUNTS[0]}, of which {AMOUNTS[1]} is the government counterpart and {AMOUNTS[2]} funds grievance redress.
The project coordinator, {STAFF[0]}, will report to the steering committee chaired by {STAFF[1]}.
Pastoralist herders and farming households compete for wells and seasonal pasture along the migration corridor, and armed groups control two crossing points.
Component 1 finances rehabilitation of boreholes and the creation of water user associations.
Component 2 supports mediation of resource disputes between herders and farmers through local committees.
"""

DOC_ONLY_TOKENS = [
    "kelmbeke", "ouaddai", "tchoukoutalia", "ngarmbaye", "doudou", "mbarkoutou", "ministere",
    "valorisation", "pastorales", "amadou", "zakaria", "fofana", "hortense", "belvaux", "diallo",
    "p512345", "pad7788", "livelihood", "restoration", "herders", "borehole", "boreholes",
]


def _words(text):
    return re.findall(r"[a-z0-9]+", text.casefold())


def build_queries():
    """Real brief, plan and query builders, wired as app.py wires them for a mAI run."""
    doc_parts = [{"label": "PROJECT DOCUMENT", "name": f"Chad-{P_NUMBER}-PAD-OUO.docx", "raw_text": DOC}]
    plan = app.build_stage1_research_plan([], "Chad", "Water", doc_parts)
    core, climate, document_text, terms = app._mai_research_inputs(
        "Chad", "Water", plan["project_profile"], hazards=["flood", "drought"])
    return core, climate, document_text, terms


def test_profile_carries_the_document_so_the_guard_has_something_to_protect():
    core, climate, document_text, terms = build_queries()
    assert len(core) == 4 and len(climate) == 3
    assert PROJECT_NAME in document_text
    assert any(P_NUMBER.casefold() in t.casefold() for t in terms)


def test_every_built_query_is_allowed_and_free_of_document_only_tokens():
    core, climate, document_text, terms = build_queries()
    grams = document_grams(document_text)
    for query in core + climate:
        verdict = check_external_query(query, protected_terms=terms, doc_grams=grams)
        assert verdict.allowed, (query, verdict.reasons)
        words = set(_words(query))
        for token in DOC_ONLY_TOKENS:
            assert token not in words, (query, token)
        for amount in AMOUNTS:
            assert amount.casefold() not in query.casefold()
        for name in (*STAFF, AGENCY, PROJECT_NAME, *DISTRICTS, *VILLAGES):
            assert name.casefold() not in query.casefold()


def test_queries_use_only_public_vocabulary():
    """Query words must come from the country, the allowlists and the fixed templates."""
    core, climate, _doc, _terms = build_queries()
    public = set()
    for phrase in ("Chad", *SECTOR_ALLOWLIST, *HAZARD_ALLOWLIST):
        public.update(_words(phrase))
    template = set(_words(
        "conflict security situation fragile state assessment ICG ACAPS humanitarian displacement "
        "situation sector challenges fragile conflict affected climate risk hazards climate change "
        "conflict security nexus sector climate vulnerability"))
    for query in core + climate:
        for word in _words(query):
            assert word in public or word in template or re.fullmatch(r"20\d\d", word), (query, word)


@pytest.mark.parametrize("adversarial", [
    f"Chad {P_NUMBER} water",
    f"{PROJECT_NAME} Chad",
    f"Chad {AMOUNTS[0]} water programme",
    f"Chad water {AMOUNTS[1]}",
    f"Chad {AMOUNTS[2]} grievance",
    "Chad FOR OFFICIAL USE ONLY water",
    "Chad confidential appraisal",
    "Pastoralist herders and farming households compete for wells and seasonal pasture",
    "armed groups control two crossing points along the migration corridor",
    "Component 1 finances rehabilitation of boreholes and the creation of water user associations",
    "Chad-P512345-PAD-OUO",
])
def test_adversarial_queries_are_blocked(adversarial):
    _core, _climate, document_text, terms = build_queries()
    verdict = check_external_query(adversarial, document_text=document_text, protected_terms=terms)
    assert not verdict.allowed, adversarial


def test_guard_blocks_lifted_sentences_and_names_in_full():
    """Names are caught when they sit in a longer lifted phrase (5-word overlap)."""
    _core, _climate, document_text, terms = build_queries()
    for lifted in (
        f"The project coordinator, {STAFF[0]}, will report to the steering committee",
        f"The project will be implemented in {DISTRICTS[0]} and {DISTRICTS[1]}, reaching the villages",
        f"Implementing agency: {AGENCY}. The project will",
    ):
        assert not check_external_query(
            lifted, document_text=document_text, protected_terms=terms).allowed, lifted


# -- storage and log audit ---------------------------------------------------

SENTENCES = [s.strip() for s in re.split(r"(?<=[.])\s+|\n", DOC) if len(s.strip()) > 40]


def _snapshot(root: Path):
    return {str(p.relative_to(root)): p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}


def test_run_route_writes_nothing_and_logs_no_document_text(monkeypatch, tmp_path, caplog):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", "1")
    stub_express(monkeypatch)
    monkeypatch.chdir(tmp_path)
    repo = Path(app.__file__).resolve().parent
    skip = {".git", "__pycache__", ".pytest_cache", "node_modules", ".playwright-mcp", ".tmp_docx_qa",
            "output", "data", ".ruff_cache", ".worktrees", ".claude", ".superpowers", ".venv", "venv"}

    def repo_files():
        found = {}
        for dirpath, dirnames, filenames in os.walk(repo):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for filename in filenames:
                if filename.endswith((".pyc", ".log", ".tmp")):
                    continue
                full = Path(dirpath) / filename
                try:
                    found[str(full)] = full.stat().st_mtime_ns
                except OSError:
                    continue
        return found

    before_repo, before_tmp = repo_files(), _snapshot(tmp_path)
    with caplog.at_level(logging.DEBUG):
        response = express([{"name": f"Chad-{P_NUMBER}-PAD-OUO.docx", "type": "text",
                             "docRole": "primary", "content": DOC}])
        response.get_data()  # drain the stream so every log call has run
    assert response.status_code == 200

    log_text = "\n".join(r.getMessage() for r in caplog.records)
    assert log_text, "the run produced no log records to audit"
    lowered = log_text.casefold()
    for sentence in SENTENCES:
        assert sentence.casefold() not in lowered, sentence
    for token in (*STAFF, AGENCY, PROJECT_NAME, *DISTRICTS, *VILLAGES, *AMOUNTS):
        assert token.casefold() not in lowered, token

    assert _snapshot(tmp_path) == before_tmp == {}
    after_repo = repo_files()
    new = sorted(set(after_repo) - set(before_repo))
    assert not new, new
    changed = sorted(k for k in before_repo if k in after_repo and before_repo[k] != after_repo[k])
    assert not changed, changed


def test_override_log_line_holds_no_document_text(monkeypatch, caplog):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", "1")
    stub_express(monkeypatch)
    strict = DOC.replace("FOR OFFICIAL USE ONLY", "STRICTLY CONFIDENTIAL", 1)
    with caplog.at_level(logging.INFO):
        response = express([{"name": "x.txt", "type": "text", "docRole": "primary", "content": strict}],
                           classification_override=True, assessment_id="a-1")
        response.get_data()
    lines = [r.getMessage() for r in caplog.records if "[ClassificationOverride]" in r.getMessage()]
    assert len(lines) == 1
    record = json.loads(lines[0].split("] ", 1)[1])
    assert set(record) == {"assessment_id", "level", "evidence"}
    for sentence in SENTENCES:
        assert sentence not in lines[0]


def test_search_gateway_only_receives_allowed_queries(caplog):
    """gather_hits is the last gate before mAI search: blocked queries never reach it."""
    from types import SimpleNamespace

    from mai_research import gather_hits

    sent = []

    class FakeSearch:
        def search(self, query):
            sent.append(query)
            return [SimpleNamespace(url=f"https://example.org/{len(sent)}", title="t", snippet="s")]

    core, climate, document_text, terms = build_queries()
    adversarial = [f"Chad {P_NUMBER} water", f"Chad {AMOUNTS[0]} programme",
                   "armed groups control two crossing points along the migration corridor"]
    with caplog.at_level(logging.INFO):
        gather_hits([*core, *adversarial, *climate], search=FakeSearch(), document_text=document_text,
                    protected_terms=terms, assessment_id="audit")
    assert sent == [*core, *climate]
    audit = "\n".join(r.getMessage() for r in caplog.records if "[ExternalQuery]" in r.getMessage())
    assert audit.count('"allowed": false') == 3
    assert P_NUMBER not in audit and "armed groups" not in audit and AMOUNTS[0] not in audit
