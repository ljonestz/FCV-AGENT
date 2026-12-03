"""Classification labels on exports: Word footer, label validation, header untouched."""
from io import BytesIO

import pytest
from docx import Document

import app

PRIORITY = {"title": "Priority 1 - Clarify siting", "risk_level": "High", "fcv_dimension": "Inclusion",
            "the_gap": "Gap.", "why_it_matters": "Why.",
            "actions": [{"document_element": "PAD", "guidance": "Do it.", "suggested_language": "Text."}]}


def download(**extra):
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": "", "priorities": [PRIORITY], "metadata": {}, **extra})
    assert resp.status_code == 200
    return Document(BytesIO(resp.data))


def footer_text(doc):
    section = doc.sections[0]
    return " ".join(p.text for p in section.footer.paragraphs) + " " + " ".join(
        p.text for p in section.first_page_footer.paragraphs)


def header_text(doc):
    section = doc.sections[0]
    return " ".join(p.text for p in section.header.paragraphs)


@pytest.mark.parametrize("label", ["Official Use Only", "Confidential", "Strictly Confidential", "Public"])
def test_word_footer_carries_label(label):
    doc = download(classification_label=label)
    assert label.upper() in footer_text(doc)
    assert "AI-assisted output" in footer_text(doc)


def test_header_banner_not_changed_by_label():
    plain = header_text(download())
    labelled = header_text(download(classification_label="Confidential"))
    assert plain == labelled


@pytest.mark.parametrize("bad", ["", None, "Secret", "official use only", "x" * 500, 7, ["Confidential"]])
def test_unknown_labels_are_dropped(bad):
    doc = download(classification_label=bad)
    text = footer_text(doc).upper()
    for label in ("OFFICIAL USE ONLY", "CONFIDENTIAL", "PUBLIC", "SECRET"):
        assert label not in text
    assert "AI-assisted output" in footer_text(doc)


def test_validator():
    assert app.validated_classification_label("Confidential") == "Confidential"
    assert app.validated_classification_label("Top Secret") == ""
    assert app.validated_classification_label(None) == ""


def test_report_meta_carries_label_only_when_valid():
    assert app._word_report_meta({"classification_label": "Official Use Only"})["document_label"] == "Official Use Only"
    assert "document_label" not in app._word_report_meta({"classification_label": "nope"})
    assert "document_label" not in app._word_report_meta({})


def test_report_footer_both_lenses():
    from fcv_docx_style import Report

    for lens in ("fcv", "climate"):
        meta = {"title": "T", "project_line": "", "running_label": "", "classification": "",
                "document_label": "Confidential"}
        text = footer_text(Report(lens, meta).doc)
        assert "CONFIDENTIAL" in text
