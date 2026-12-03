import json
import logging

import pytest

from fcv_external_query import (
    QueryVerdict,
    build_public_brief,
    check_external_query,
    climate_queries,
    core_queries,
    document_grams,
    log_external_query,
)

DOC = (
    "The project will rehabilitate rural water points across the northern "
    "districts of the country and strengthen local committees for maintenance."
)


@pytest.mark.parametrize("q,reason", [
    ("P512345 water results", "project_id"),
    ("US$ 150 million Chad grant", "money_amount"),
    ("150m USD", "money_amount"),
    ("official use only", "classification_marking"),
    ("Strictly Confidential note", "classification_marking"),
])
def test_blocked_patterns(q, reason):
    v = check_external_query(q)
    assert not v.allowed and reason in v.reasons


def test_overlap_five_blocked_four_allowed():
    five = "rehabilitate rural water points across"
    four = "rehabilitate rural water points"
    assert check_external_query(five, document_text=DOC).reasons == ("document_overlap",)
    assert check_external_query(four, document_text=DOC).allowed


def test_protected_term_case_insensitive():
    v = check_external_query("Chad Lac Resilience news", protected_terms=["LAC resilience"])
    assert v.reasons == ("protected_term",)


def test_public_query_allowed():
    assert check_external_query("Chad conflict and displacement trends 2026").allowed


def test_brief_country_sector_hazards():
    b = build_public_brief("Chad - LAC Health", "Health", year=2026)
    assert b.country == "Chad" and b.sector == "Health" and b.region == ""
    assert build_public_brief("Chad", "Secret Project X", year=2026).sector == ""
    b = build_public_brief("Chad", "Water", hazards=["Flood", "bogus", "flood"], year=2026)
    assert b.hazards == ("flood",)
    assert build_public_brief("Yemen, Republic of", "", year=2026).country == "Yemen"


def test_templates_pass_guard_and_are_clean():
    b = build_public_brief("Chad", "Water", hazards=["flood", "drought"], year=2026)
    core, climate = core_queries(b), climate_queries(b)
    assert len(core) == 4 and len(climate) == 3
    for q in core + climate:
        assert check_external_query(q, document_text=DOC).allowed, q
        assert "  " not in q and q == q.strip()
    empty = build_public_brief("Chad", "", year=2026)
    for q in core_queries(empty) + climate_queries(empty):
        assert "  " not in q
    assert core_queries(build_public_brief("", "Water", year=2026)) == []


def test_log_one_json_line_no_document_text(caplog):
    v = QueryVerdict(False, ("project_id",))
    with caplog.at_level(logging.INFO, logger="fcv.external_query"):
        log_external_query("Chad water", v, provider="anthropic", assessment_id="a1")
    msg = caplog.records[-1].getMessage()
    assert msg.startswith("[ExternalQuery] ")
    data = json.loads(msg.split(" ", 1)[1])
    assert set(data) == {
        "time", "assessment_id", "provider", "allowed", "reasons", "query", "query_chars",
    }
    assert data["allowed"] is False and data["reasons"] == ["project_id"]
    assert data["query"] == "[redacted]" and data["query_chars"] == len("Chad water")


def test_log_allowed_query_kept(caplog):
    with caplog.at_level(logging.INFO, logger="fcv.external_query"):
        log_external_query("Chad water", QueryVerdict(True, ()), provider="p", assessment_id="a")
    data = json.loads(caplog.records[-1].getMessage().split(" ", 1)[1])
    assert data["query"] == "Chad water" and "query_chars" not in data


@pytest.mark.parametrize("raw,expected", [
    ("Chad PAD for the XYZ Water Project", ""),
    ("Lake Chad Basin Emergency Recovery Project", ""),
    ("Rehabilitate rural water points, Chad", "Chad"),
    ("Chad (Ndjamena Urban Resilience)", "Chad"),
    ("Chad/LAC Health", "Chad"),
    ("Chad - LAC Health", "Chad"),
    ("Atlantis", ""),
    ("", ""),
])
def test_country_is_allowlisted(raw, expected):
    assert build_public_brief(raw, "Health", year=2026).country == expected


def test_queries_empty_without_country():
    b = build_public_brief("Chad PAD for the XYZ Water Project", "Water", year=2026)
    assert b.country == "" and core_queries(b) == [] and climate_queries(b) == []


@pytest.mark.parametrize("q", [
    "XAF 150 000", "150 000 000 FCFA", "Chad budget 1,500,000", "Chad 5000 households",
])
def test_local_currency_and_large_numbers_blocked(q):
    assert "money_amount" in check_external_query(q).reasons


def test_year_not_money():
    assert check_external_query("Chad conflict trends 2026").allowed
    assert check_external_query("Chad conflict trends 2025 2026").allowed


def test_ouo_marking():
    assert "classification_marking" in check_external_query("Chad OUO memo").reasons


@pytest.mark.parametrize("q", ["P 512345 water", "P-512345 water"])
def test_spaced_project_ids(q):
    assert "project_id" in check_external_query(q).reasons


def test_protected_terms_word_boundary_and_min_length():
    assert check_external_query("Chad health 2026", protected_terms=["ch"]).allowed
    v = check_external_query("xyz water access", protected_terms=["XYZ Water"])
    assert v.reasons == ("protected_term",)
    assert check_external_query("xyzwater access", protected_terms=["xyz"]).allowed


def test_precomputed_doc_grams():
    grams = document_grams(DOC)
    q = "rehabilitate rural water points across"
    assert check_external_query(q, doc_grams=grams).reasons == ("document_overlap",)
    assert check_external_query("rehabilitate rural water points", doc_grams=grams).allowed
