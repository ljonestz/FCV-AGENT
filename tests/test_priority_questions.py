import json

from app import (
    PRIORITY_QUESTIONS_MAX,
    build_priority_questions_block,
    normalize_priority_questions,
)


def test_normalize_trims_dedupes_and_ids():
    raw = ["  How well does it address gender?  ", "How well does it address gender?", "", "Second question"]
    out = normalize_priority_questions(raw)
    assert [q['question'] for q in out] == ["How well does it address gender?", "Second question"]
    assert [q['id'] for q in out] == ["q1", "q2"]


def test_normalize_accepts_dicts_and_caps():
    raw = [{"question": f"Q{i}"} for i in range(PRIORITY_QUESTIONS_MAX + 5)]
    out = normalize_priority_questions(raw)
    assert len(out) == PRIORITY_QUESTIONS_MAX


def test_build_block_empty_when_no_questions():
    assert build_priority_questions_block([], 2) == ''


def test_build_block_stage2_has_rating_guardrail():
    qs = [{"id": "q1", "question": "Feasible in the security context?"}]
    s1 = build_priority_questions_block(qs, 1)
    s2 = build_priority_questions_block(qs, 2)
    assert "Do NOT attempt to answer them directly" in s1
    assert "GUARDRAIL" not in s1
    assert "must NOT change your Sensitivity" in s2


from app import extract_focus_questions


def test_extract_focus_questions_happy_path():
    text = (
        "preamble %%%FOCUS_QUESTIONS_START%%%"
        + json.dumps({"responses": [
            {"id": "q1", "question": "Q1", "status": "addressed", "direct_answer": "A1",
             "evidence_basis": "E1", "linked_priorities": ["Priority 1 · Do X"], "confidence_gap_note": "N1"},
            {"id": "q2", "question": "Q2", "status": "partially_addressed", "direct_answer": "A2",
             "evidence_basis": "E2", "linked_priorities": [], "confidence_gap_note": "N2"},
        ]})
        + "%%%FOCUS_QUESTIONS_END%%% trailing"
    )
    out = extract_focus_questions(text)
    assert out['error'] is False
    assert len(out['responses']) == 2
    assert out['summary'] == {'addressed': 1, 'partially_addressed': 1, 'not_yet_addressed': 0}


def test_extract_focus_questions_coerces_bad_status():
    text = ("%%%FOCUS_QUESTIONS_START%%%"
            + json.dumps({"responses": [{"id": "q1", "question": "Q", "status": "maybe", "direct_answer": "A"}]})
            + "%%%FOCUS_QUESTIONS_END%%%")
    out = extract_focus_questions(text)
    assert out['responses'][0]['status'] == 'not_yet_addressed'
    assert out['responses'][0]['linked_priorities'] == []


def test_extract_focus_questions_salvages_truncated_json():
    text = ('%%%FOCUS_QUESTIONS_START%%%\n{"responses": [\n'
            '{"id": "q1", "question": "Q1", "status": "addressed", "direct_answer": "A1",'
            ' "evidence_basis": "E1", "linked_priorities": [], "confidence_gap_note": "N1"},\n'
            '{"id": "q2", "question": "Q2", "status": "addr')  # truncated mid-entry
    out = extract_focus_questions(text)
    assert len(out['responses']) == 1
    assert out['responses'][0]['id'] == 'q1'


def test_extract_focus_questions_empty_on_no_marker():
    out = extract_focus_questions("no markers here")
    assert out['error'] is True
    assert out['responses'] == []


def test_extract_focus_questions_passes_overview():
    text = ("%%%FOCUS_QUESTIONS_START%%%"
            + json.dumps({"overview": "Intro text.", "responses": [
                {"id": "q1", "question": "Q", "status": "addressed", "direct_answer": "A",
                 "evidence_basis": "E", "linked_priorities": [], "confidence_gap_note": "N"}]})
            + "%%%FOCUS_QUESTIONS_END%%%")
    out = extract_focus_questions(text)
    assert out['overview'] == "Intro text."
    assert out['responses'][0]['status'] == 'addressed'


def test_landing_two_box_intake_and_review_comments_without_question_marks():
    import subprocess
    from pathlib import Path

    from tests.test_readout_ui_simplification import _extract_js_function

    index_path = Path(__file__).resolve().parents[1] / "index.html"
    source = index_path.read_text(encoding="utf-8")

    # Old detection strip, example chips, programme-context checkbox, and separate context dropdown are removed; context and stage sit inside one collapsed-by-default drawer.
    assert 'id="user-context"' in source
    assert 'id="review-comments"' in source
    assert source.index('id="optional-settings-drawer"') < source.index('id="context-box-section"') < source.index('id="review-stage-section"')
    assert '<div class="opt-drawer-body" id="optional-settings-body" hidden>' in source
    for gone in ('id="pq-confirm"', 'pqPanelEnabled', 'class="context-chip"', 'id="include-programme-context"', 'id="context-toggle"'):
        assert gone not in source, gone

    helpers = "\n".join([
        "const PQ_MAX = 10;",
        "const PQ_BULLET_RE = /^\\s*(?:\\d+[.)]|[-•*])\\s*/;",
        _extract_js_function(source, "parseReviewComments"),
        _extract_js_function(source, "detectQuestionFallback"),
        _extract_js_function(source, "getPriorityQuestions"),
    ])

    script = helpers + r"""
const assert = require('assert');
// 1. Declarative peer-review comments without question marks
assert.deepStrictEqual(
  parseReviewComments("1. Clarify targeting in northern communes.\n2. Address SEA/SH reporting for women."),
  ["Clarify targeting in northern communes.", "Address SEA/SH reporting for women."]
);
// 2. Inline numbered items + bulleted items + blank-line paragraphs (no '?')
assert.deepStrictEqual(
  parseReviewComments("1. Check partner vetting 2. Confirm grievance route"),
  ["Check partner vetting", "Confirm grievance route"]
);
assert.deepStrictEqual(
  parseReviewComments("- First declarative point\n  continued on next line.\n* Second bullet point"),
  ["First declarative point continued on next line.", "Second bullet point"]
);
assert.deepStrictEqual(
  parseReviewComments("Paragraph one comment with no question mark.\n\nParagraph two comment."),
  ["Paragraph one comment with no question mark.", "Paragraph two comment."]
);
// 3. Single prose block treated as 1 point
assert.deepStrictEqual(
  parseReviewComments("Please review whether land tenure risks are adequately mitigated."),
  ["Please review whether land tenure risks are adequately mitigated."]
);
// 4. Deduplication + cap at PQ_MAX (10)
const twelve = Array.from({length: 12}, (_, i) => `${i + 1}. Comment ${i + 1}`).join("\n");
assert.strictEqual(parseReviewComments(twelve).length, 10);

// 5. getPriorityQuestions combines Box 2 (any text) + Box 1 (? fallback only)
const fields = {
  'review-comments': { value: "Clarify targeting in the north.\nCheck partner screening" },
  'user-context': { value: "Conflict intensified last month.\nDoes the GRM reach women safely?\nFocus on Lac basin." }
};
const document = { getElementById: id => fields[id] || null };
assert.deepStrictEqual(
  getPriorityQuestions(),
  ["Clarify targeting in the north.", "Check partner screening", "Does the GRM reach women safely?"]
);
"""
    res = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert res.returncode == 0, res.stderr


def test_priority_points_styling_and_word_annex_d(tmp_path):
    from io import BytesIO
    from pathlib import Path
    from docx import Document
    import app as app_mod

    index_source = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
    assert "function pqParaHtml(text)" in index_source
    assert ".pq-a{ font-size:12.5px;" in index_source
    assert "pqParaHtml(p)" in index_source
    assert "const detailAnnexHtml=forExport?stage2DetailAnnexHtml():'';" in index_source

    payload = {
        "summary": "### Opening Assessment\n\nSummary para one. More detail.\n\nSecond para.",
        "concise_readout": {
            "summary": ["First snapshot sentence. Second sentence.", "Gap one. Gap two. Action three."]
        },
        "priorities": [],
        "focus_questions": {
            "overview": "Single overview sentence.",
            "responses": [{
                "question": "Clarify targeting in the north.",
                "direct_answer": "First substantive sentence. Second supporting sentence.\n\nSingle sentence follow-up.",
                "linked_priorities": ["Priority 1"],
                "confidence_gap_note": "Annex data is thin.",
            }],
        },
    }
    res = app_mod.app.test_client().post("/api/download-report", json=payload)
    assert res.status_code == 200
    doc = Document(BytesIO(res.data))
    paras = [p for p in doc.paragraphs if p.text.strip()]
    texts = [p.text for p in paras]
    annex_idx = next(i for i, t in enumerate(texts) if "Annex D. Responses to Your Priority Points" in t)
    assert annex_idx > texts.index("Annex C. Guidance and sources")

    first_ans = next(p for p in paras[annex_idx:] if "First substantive sentence." in p.text)
    bold_runs = [r.text for r in first_ans.runs if r.bold]
    non_bold_runs = [r.text for r in first_ans.runs if not r.bold]
    assert "".join(bold_runs).strip() == "First substantive sentence."
    assert "Second supporting sentence." in "".join(non_bold_runs)
    assert all(r.font.size.pt == 9.5 for r in first_ans.runs if r.font.size)

    single_ans = next(p for p in paras[annex_idx:] if "Single sentence follow-up." in p.text)
    assert not any(r.bold for r in single_ans.runs)

