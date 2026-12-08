"""Classification marking detection (phase 2, Official Use documents)."""
import pytest

from fcv_classification import (
    LEVELS,
    allowed_levels,
    detect_classification,
    highest,
    label_for,
)

BODY = (
    "The project will support rural water supply in three districts. "
    "Implementation arrangements are described in Annex 2.\n"
)


def level(text):
    return detect_classification(text)["level"]


def test_levels_ordered():
    assert LEVELS == ("public", "official_use", "confidential", "strictly_confidential")


@pytest.mark.parametrize("cover", [
    "FOR OFFICIAL USE ONLY\nReport No: PAD1234\n",
    "Document of\nThe World Bank\nFOR OFFICIAL USE ONLY\n",
    "for official use only\nProject Appraisal Document\n",
    "Official Use Only\n",
    "  *Official Use Only*  \n",
    "OUO\n",
    "Classification: Official Use Only\n",
    "World Bank Group Official Use Only\n",
    "World Bank - Official Use Only\n",
    "Official Use Only (OUO)\n",
    "Official Use Only (FOUO)\n",
])
def test_official_use_lines(cover):
    assert level(cover + BODY) == "official_use"


@pytest.mark.parametrize("cover", [
    "CONFIDENTIAL\n", "Confidential\n", "confidential\n",
    "WBG Confidential\n", "WBG: Confidential\n", "Information Classification: Confidential\n",
])
def test_confidential_lines(cover):
    assert level(cover + BODY) == "confidential"


@pytest.mark.parametrize("cover", [
    "STRICTLY CONFIDENTIAL\n", "Strictly Confidential\n", "strictly confidential\n",
])
def test_strictly_confidential_lines(cover):
    assert level(cover + BODY) == "strictly_confidential"


@pytest.mark.parametrize("header", [
    "Report No: PAD1234 | FOR OFFICIAL USE ONLY | Page 3",
    "Project Paper - Water Sector Support CONFIDENTIAL Page 2 of 40",
    "CONFIDENTIAL DRAFT",
    "CONFIDENTIAL PAGE 3",
    "CONFIDENTIAL ANNEX 2",
    "CONFIDENTIAL COPY",
    "CONFIDENTIAL DOCUMENT",
    "STRICTLY CONFIDENTIAL - Draft for discussion",
])
def test_embedded_all_caps_marking(header):
    result = detect_classification(BODY * 10 + header + "\n" + BODY)
    assert result["level"] != "unknown"
    assert result["evidence"] == "header or footer text"


def test_public_disclosure_and_cover_vs_body_public():
    text = "Public Disclosure Authorized\nReport No: PAD1234\n" + BODY
    assert level(text) == "public"
    assert level("Public Disclosure Copy\n" + BODY) == "public"
    assert level("Public\n" + BODY) == "public"
    assert level(BODY * 20 + "Classification: Public\n") == "public"
    assert level(BODY * 20 + "Public Disclosure Authorized\n") == "public"
    # Bare "Public" deep in document body (e.g. a table cell) does not mark the document Public.
    assert level(BODY * 20 + "Public\n" + BODY) == "unknown"


def test_header_footer_text_parameter():
    result = detect_classification(BODY, header_footer_text="STRICTLY CONFIDENTIAL\n")
    assert result == {"level": "strictly_confidential", "evidence": "header or footer text"}
    result_conf = detect_classification(BODY, header_footer_text="Project Paper | CONFIDENTIAL | Page 2")
    assert result_conf == {"level": "confidential", "evidence": "header or footer text"}


@pytest.mark.parametrize("prose", [
    "A confidential grievance channel will be set up for workers.",
    "The Access to Information Policy on confidential information applies.",
    "Staff handle official use only data under the Bank directive on information.",
    "Consultations will be kept strictly confidential where requested.",
    "CONFIDENTIAL INFORMATION is defined in the Access to Information Policy.",
    "The public disclosure authorized by the Board is described below.",
])
def test_prose_does_not_count(prose):
    assert level(BODY + prose + "\n" + BODY) == "unknown"


def test_no_marking_is_unknown():
    assert detect_classification(BODY) == {"level": "unknown", "evidence": ""}
    assert detect_classification("") == {"level": "unknown", "evidence": ""}
    assert detect_classification(None)["level"] == "unknown"


def test_highest_wins():
    text = ("Public Disclosure Authorized\nFOR OFFICIAL USE ONLY\n" + BODY
            + "Confidential\n" + BODY)
    assert level(text) == "confidential"
    assert level(text + "STRICTLY CONFIDENTIAL\n") == "strictly_confidential"


def test_ouo_outranks_public():
    assert level("Public Disclosure Authorized\nOFFICIAL USE ONLY\n" + BODY) == "official_use"


def test_evidence_is_label_not_text():
    secret = "Hidden Village Rehabilitation Programme P512345"
    result = detect_classification("FOR OFFICIAL USE ONLY\n" + secret + "\n" + BODY)
    assert result["evidence"] in {"cover line", "marking line", "header or footer text"}
    assert "Village" not in str(result) and "P512345" not in str(result)
    late = detect_classification(BODY * 30 + "Confidential\n")
    assert late["evidence"] == "marking line"
    assert detect_classification("Confidential\n" + BODY)["evidence"] == "cover line"


def test_highest_helper():
    assert highest([]) == "unknown"
    assert highest(["unknown", "public"]) == "public"
    assert highest(["public", "confidential", "official_use"]) == "confidential"
    assert highest(["official_use", "strictly_confidential"]) == "strictly_confidential"
    assert highest(["bogus", "official_use"]) == "official_use"


def test_labels():
    assert label_for("public") == "Public"
    assert label_for("official_use") == "Official Use Only"
    assert label_for("confidential") == "Confidential"
    assert label_for("strictly_confidential") == "Strictly Confidential"
    assert label_for("unknown") == ""


def test_allowed_levels():
    assert allowed_levels(True) == {"public", "official_use", "confidential", "unknown"}
    assert allowed_levels(False) == {"public", "unknown"}


def test_french_classification_markings_and_headings():
    assert detect_classification("STRICTEMENT CONFIDENTIEL\nTexte interne")["level"] == "strictly_confidential"
    assert detect_classification("Usage officiel uniquement")["level"] == "official_use"
    assert detect_classification("Groupe de la Banque mondiale - Confidentiel")["level"] == "confidential"
    assert detect_classification("Diffusion publique autorisée")["level"] == "public"
    assert detect_classification("Annexe 2\nCONFIDENTIEL INFORMATIONS sur les plaintes")["level"] == "unknown"
