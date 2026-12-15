"""Climate-FCV do-no-harm post-check (Syria rerun, 2026-12-07).

The verified reader must stay byte-identical, so protection notes travel alongside it as
``protection_notes`` and both renderers list them under "Points to verify before sharing"."""

import copy
import json
from pathlib import Path

import docx

import app
from tests.test_fcv_readout import CLIMATE_READER, climate

REGISTRY = ("The registry disaggregation by displacement or return status can be used to check who is reached.")
NOTE_START = "Recording displacement or return status against individual records"


def _reader_with(text):
    reader = copy.deepcopy(CLIMATE_READER)
    reader["priorities"][0]["narrative"] = text
    return reader


def test_climate_protection_notes_flag_registry_displacement_status():
    notes = app.climate_protection_notes(_reader_with(REGISTRY))
    assert len(notes) == 1 and notes[0].startswith(NOTE_START)
    assert app.climate_protection_notes(CLIMATE_READER) == []
    assert app.climate_protection_notes(None) == []
    readout = {"priorities": [{"rank": 1, "summary": "Lists will be published in each village."}]}
    assert any(n.startswith("Publishing beneficiary names") for n in app.climate_protection_notes({}, readout))


def test_done_fields_carry_notes_without_touching_the_reader():
    reader = _reader_with(REGISTRY)
    before = json.dumps(reader, sort_keys=True)

    def fake(prompt):
        return json.dumps({"dd_checklist": [], "watch_list": []})

    done = app.climate_review_stage_done_fields(reader, "ir", {}, "design", call=fake)
    assert done["protection_notes"] and done["protection_notes"][0].startswith(NOTE_START)
    assert json.dumps(reader, sort_keys=True) == before

    def broken(prompt):
        raise RuntimeError("provider down")

    # The notes do not depend on the optional checklist call.
    assert app.climate_review_stage_done_fields(reader, "ir", {}, "design", call=broken)["protection_notes"]


def test_browser_and_word_list_the_notes_under_points_to_verify(tmp_path):
    from sector_lenses.climate_verified_render import write_reader_docx

    note = app.climate_protection_notes(_reader_with(REGISTRY))[0]
    dd = {"next_review_label": "Decision Review", "dd_checklist": [], "watch_list": [], "climate_readout": {},
          "protection_notes": [note]}
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "ddChecklist": dd})
    verify = html.split("Points to verify before sharing")
    assert len(verify) == 2 and NOTE_START in verify[1]

    path = tmp_path / "climate.docx"
    write_reader_docx(CLIMATE_READER, path, dd=dd)
    text = "\n".join(p.text for p in docx.Document(str(path)).paragraphs)
    assert NOTE_START in text
    assert text.casefold().index("points to verify before sharing") < text.index(NOTE_START)


def test_session_state_keeps_protection_notes():
    root = Path(app.__file__).parent
    assert "protection_notes:Array.isArray(p.protection_notes)" in (root / "index.html").read_text(encoding="utf-8")
    assert "'climate_readout', 'protection_notes')" in (root / "app.py").read_text(encoding="utf-8")
