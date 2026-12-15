"""Climate priority details keep readable qualifications and hide machine metadata."""
from copy import deepcopy
from html import escape
from io import BytesIO
import json
import re

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from sector_lenses.climate_verified_render import build_reader_model, render_reader_html, write_reader_docx
from sector_lenses.climate_verified_prompts import _recommendation_prompt
from sector_lenses.climate_verified_schemas import CANDIDATE_SCHEMA
from tests.test_climate_verified_render import _assessment
from tests.test_climate_lens_frontend import _readout_harness, _run_node

import pytest


def _docx_body_paragraphs(document: Document) -> list[str]:
    """Return body paragraphs in OOXML order, including paragraphs in tables."""
    return [Paragraph(element, document).text for element in document.element.body.iter(qn("w:p"))]


def _model():
    assessment = _assessment()
    assessment['operation_context'] = {'document_type': 'PCN', 'instrument_type': 'IPF'}
    assessment['priorities'] = assessment['priorities'][:1]
    priority = assessment['priorities'][0]
    priority.update(
        narrative='Flood-season access needs attention.\n\nRevise the PCN implementation arrangements to identify continuity responsibilities.',
        limitation='Detailed arrangements may follow later in preparation. Keep unresolved responsibilities explicit.',
        caution='Confirm funding coverage with the task team. Do not assume that any asset is excluded.',
        enhanced_action='Prepare a site-level continuity map.',
        enhanced_activation='If the site list and access information become available.',
    )
    return assessment, build_reader_model(assessment)


def test_html_and_word_details_keep_qualifications_without_the_field_dump():
    assessment, model = _model()
    before = deepcopy(model)
    page = render_reader_html(model)
    detail = re.search(r'<details class="climate-priority-detail">(.*?)</details>', page, re.S).group(1)
    output = BytesIO()
    write_reader_docx(model, output)
    paragraphs = _docx_body_paragraphs(Document(output))
    normalized_paragraphs = [paragraph.casefold() for paragraph in paragraphs]
    start = next(i for i, paragraph in enumerate(normalized_paragraphs)
                 if "priority 1" in paragraph)
    # The Points to check section is gone; the priorities now end where the "Before the ..." close starts.
    end = next((i for i, paragraph in enumerate(normalized_paragraphs) if i > start and paragraph.startswith("before the")),
               len(normalized_paragraphs))
    word = '\n'.join(paragraphs[start:end])
    priority = model['priorities'][0]
    for text in (detail, word):
        for value in (priority['limitation'], priority['caution'], priority['enhanced_action'], priority['enhanced_activation']):
            assert value in text
        normalized_text = text.casefold()
        for label in ('Minimum action:', 'Decision:', 'Completion evidence:', 'Completion evidence status:',
                      'Limitation:', 'Caution:', 'Guidance basis:', 'Drafting status:',
                      'Where this fits in the project cycle', 'updated_section', 'GUIDE-PCN-DESIGN'):
            assert label.casefold() not in normalized_text
        assert 'Suggested targeted text for the current project document.' in text
        assert 'PCN' in text and 'Project Description' in text
    assert 'Suggested lead: Task team'.casefold() in detail.casefold()
    assert 'Confidence: medium'.casefold() in detail.casefold()
    assert 'suggested lead' in word.casefold() and 'task team' in word.casefold()
    assert 'confidence' in word.casefold() and 'medium' in word.casefold()
    assert '<p class="climate-priority-detail-prose">' + escape(priority['limitation']) + '</p>' in detail
    assert model == before
    assert assessment['priorities'][0]['completion_evidence_status'] == 'updated_section'


def test_details_do_not_repeat_qualifications_already_visible_or_conditional_work():
    _, model = _model()
    priority = model['priorities'][0]
    priority['narrative'] += '\n\n' + priority['limitation'] + '\n\n' + priority['enhanced_action'] + ' ' + priority['enhanced_activation']
    detail = re.search(r'<details class="climate-priority-detail">(.*?)</details>', render_reader_html(model), re.S).group(1)
    assert priority['limitation'] not in detail
    assert priority['enhanced_action'] not in detail
    assert priority['caution'] in detail


def test_browser_card_shows_narrative_optional_work_and_drafting_without_field_dump():
    _, model = _model()
    script = _readout_harness() + rf"""
const reader={json.dumps(model)};
const html=renderClimateVerifiedAssessment(reader);
const card=html.match(/<details class="fr-pc"[\s\S]*?<\/details>/)[0].replace(/<\/?strong>/g,'');
for(const expected of ['Flood-season access needs attention.','Revise the PCN implementation arrangements to identify continuity responsibilities.',
  'Prepare a site-level continuity map.','Suggested Text','PCN, Project Description']){{
 if(!card.includes(expected))throw new Error('Missing '+expected+' | '+card);
}}
for(const omitted of ['Minimum action:','Recommendation:','Limitation:','Caution:','How to confirm completion:',
  'Where this fits in the project cycle','updated_section','GUIDE-PCN-DESIGN']){{
 if(card.includes(omitted))throw new Error('Unwanted field dump '+omitted);
}}
"""
    result = _run_node(script)
    assert result.returncode == 0, result.stderr


def test_browser_card_keeps_limitation_and_caution_qualifications_escaped():
    _, model = _model()
    model['priorities'][0]['caution'] += ' Preserve <community> access & qualifications.'
    script = _readout_harness() + rf"""
const html=renderClimateVerifiedAssessment({json.dumps(model)});
for(const expected of ['Detailed arrangements may follow','Do not assume that any asset is excluded.',
  'If the site list and access information become available.','&lt;community&gt; access &amp; qualifications.']){{
 if(!html.includes(expected))throw new Error('Missing '+expected);
}}
if(html.includes('<community>'))throw new Error('Unescaped prose');
"""
    result = _run_node(script)
    assert result.returncode == 0, result.stderr


def test_generation_uses_existing_fields_for_complementary_detail_prose():
    prompt = ' '.join(_recommendation_prompt({}).split())
    assert 'Practical considerations' in prompt
    assert 'complementary paragraphs' in prompt
    assert 'Do not repeat the visible action' in prompt


def test_generation_matches_main_fcv_depth_and_direct_operational_advice():
    prompt = ' '.join(_recommendation_prompt({}).split())
    assert 'about 300-500 words' in prompt
    assert 'four to six paragraphs' in prompt
    assert '110-220 words' not in prompt
    assert 'Use direct verbs such as Revise, Specify, Assess, Include and Agree' in prompt
    assert 'proposed operational arrangements' in prompt
    assert "Do not end every recommendation with 'The result would be'" in prompt
    assert 'reader-facing statements' in prompt
    assert 'preparation discussion' in prompt
    assert 'missing evidence from a confirmed omission' in prompt
    description = CANDIDATE_SCHEMA['properties']['narrative']['description']
    assert '300-500 words' in description
    assert 'Four to six paragraphs' in description
