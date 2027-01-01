/* Word-aligned Stage 3 readout renderer, shared by the screen and the Share .html export. */
(function (root) {
  'use strict';

  const FCV_SCALE = ['Extremely Low', 'Very Low', 'Low', 'Adequate', 'Well Embedded', 'Very Well Embedded'];
  const CLIMATE_SCALE = ['very_limited', 'limited', 'moderate', 'strong', 'very_strong'];
  const FOCUS_LABELS = { '[S]': 'Sensitivity', '[R]': 'Responsiveness', '[S+R]': 'Sensitivity + Responsiveness' };

  // One definition per dimension, shared by the scorecard tile and the ratings row.
  const DEFINITIONS = {
    sensitivity: 'How well does the project design fit its FCV context, avoiding harm and accounting for conflict and fragility dynamics?',
    responsiveness: 'Does the project actively contribute to addressing FCV drivers? Not expected for every project.',
    climateSensitivity: 'How well does the design recognize and manage interacting climate and FCV risks, and avoid doing harm?',
    climateResponsiveness: 'Does the project use relevant opportunities to generate wider peace and social dividends? Not expected for every project.',
  };
  // Set under the responsiveness sub-heading on both routes (Word: fcv_docx_style.RESPONSIVENESS_INTRO).
  const RESPONSIVENESS_INTRO = "Responsiveness is not required of every project. It is good practice where the context and the project's objectives allow it, so read what follows as an opportunity to consider rather than a gap to close.";
  const responsivenessIntroHtml = k => `<p class="fr-note fr-resp-intro" dir="auto">${k.esc(RESPONSIVENESS_INTRO)}</p>`;

  const CLOSING_LINE = 'This automated screening supports task-team judgment. It is not a compliance, eligibility or clearance decision.';
  const CONTACT_LINE = 'For inquiries about the FCV Project Screener, contact Lindsey Jones, Senior Climate Change Specialist, WBG FCV Department.';

  // Self-contained handlers (no model text) so they also work in the Share .html export.
  const COPY_DRAFT_HANDLER = "navigator.clipboard&&navigator.clipboard.writeText(this.closest('.fr-draft').querySelector('.fr-draft-text').innerText);this.textContent='Copied'";
  const EXPAND_ALL_HANDLER = "var d=Array.prototype.slice.call(this.closest('.fr-section').querySelectorAll('details.fr-pc')),o=d.some(function(x){return !x.open});d.forEach(function(x){x.open=o});this.textContent=o?'Collapse all':'Expand all'";
  // The S/R focus tag, FCV Strategy shift and authority basis stay in the Stage 3 JSON but are not shown
  // (legacy labels, owner request 2026-11-27).
  const PRIORITIES_HREF = '__fr_priorities__';
  // Points the count tile at the rendered priorities section (numbers vary when sections are skipped).
  function linkPriorities(html, list) {
    const hit = list.find(x => x.title === 'Priority Actions for the Task Team');
    return html.split('#' + PRIORITIES_HREF).join('#' + (hit ? hit.id : 'fr-s01'));
  }
  const CHEVRON_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" focusable="false"><polyline points="6 9 12 15 18 9"/></svg>';

  function stripBold(text) {
    return String(text || '').replace(/\*\*/g, '').trim();
  }

  function splitParagraphs(text) {
    return String(text || '').split(/\n\s*\n+/).map(p => p.trim()).filter(Boolean);
  }

  function parseStage3Sections(markdown) {
    let text = String(markdown || '').replace(/\r\n?/g, '\n');
    text = text.replace(/^\s*---\s*\n[\s\S]*?\n---[ \t]*(?:\n|$)/, '');
    text = text.replace(/%{2,3}[A-Z][A-Z0-9_]*(?::[^%\n]*)?%{2,3}/g, '');
    text = text.replace(/^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/gm, '');
    text = text.replace(/^#\s+.*$/m, '');
    const sections = { snapshot: '', leadRest: '', framing: '', context: '', strengths: '', gaps: '', risk: '', other: [], found: false };
    const blocks = [];
    let current = { heading: '', level: 0, lines: [] };
    text.split('\n').forEach(line => {
      const match = line.match(/^(#{2,4})\s+(.+?)\s*#*\s*$/);
      if (match) {
        blocks.push(current);
        current = { heading: match[2].trim(), level: match[1].length, lines: [] };
      } else {
        current.lines.push(line);
      }
    });
    blocks.push(current);
    const keyOf = block => block.heading.replace(/[*_:]/g, '').trim().toLowerCase();
    const bodyOf = block => block.lines.join('\n').trim();
    const isTop = block => !block.heading || block.level === 2;
    const leadBlock = blocks.find(b => isTop(b) && /executive summary/.test(keyOf(b)) && bodyOf(b))
      || blocks.find(b => isTop(b) && bodyOf(b));
    let watchLevel = 0;
    blocks.forEach(block => {
      const body = bodyOf(block);
      const key = keyOf(block);
      if (watchLevel) {
        if (block.level > watchLevel) return;
        watchLevel = 0;
      }
      if (isTop(block)) {
        if (body && block !== leadBlock) sections.other.push({ heading: block.level === 2 ? block.heading : '', body });
        return;
      }
      if (/^opening assessment/.test(key)) { sections.snapshot = body; sections.snapshotHeading = true; }
      else if (/^operational context/.test(key)) sections.context = body;
      else if (/^strengths?$/.test(key)) sections.strengths = body;
      else if (/^(potential |key )?gaps$/.test(key)) sections.gaps = body;
      else if (/^fcv risk exposure/.test(key)) sections.risk = body;
      else if (/watch list/.test(key)) watchLevel = block.level;
      else if (body) sections.other.push({ heading: block.heading, body });
    });
    const lead = leadBlock ? bodyOf(leadBlock) : '';
    const leadHeading = leadBlock && leadBlock.level === 2 && !/executive summary/.test(keyOf(leadBlock)) ? leadBlock.heading : '';
    // Untitled Executive Summary lead text stays with the snapshot; a titled lead block keeps its heading.
    const keepLead = body => {
      if (leadHeading) sections.other.unshift({ heading: leadHeading, body });
      else sections.leadRest = body;
    };
    // Untitled text before the Executive Summary heading, when an Opening Assessment exists, is the
    // model's note preamble ("This note offers peer input ..."). It frames the suggestions rather than
    // assessing the project, so it moves to the priorities instead of sitting under the snapshot.
    const esIndex = blocks.findIndex(b => /executive summary/.test(keyOf(b)));
    const preamble = sections.snapshot && leadBlock && !leadBlock.heading && esIndex > blocks.indexOf(leadBlock);
    if (preamble) {
      sections.framing = lead;
    } else if (!sections.snapshot && lead) {
      const paragraphs = splitParagraphs(lead);
      const first = paragraphs.shift() || '';
      // A bold opening span is the verdict; the rest of that paragraph is supporting text.
      const boldLead = first.match(/^\*\*([^*]+?)\*\*\s*([\s\S]*\S)\s*$/);
      if (boldLead) {
        sections.snapshot = boldLead[1];
        paragraphs.unshift(boldLead[2]);
      } else {
        sections.snapshot = first;
      }
      if (paragraphs.length) keepLead(paragraphs.join('\n\n'));
    } else if (lead) {
      keepLead(lead);
    }
    sections.snapshot = stripBold(sections.snapshot);
    sections.found = !!(sections.context || sections.strengths || sections.gaps ||
      (sections.snapshot && blocks.some(b => b.heading)));
    return sections;
  }

  const STAGE_TAG_RE = /\s*\[(?:S|R|S\+R)\]/g;
  // Spec pattern, but only spaces or tabs before "Tagged" so a paragraph break before the sentence survives.
  const TAG_JUSTIFICATION_RE = /[ \t]*Tagged \[(?:S|R|S\+R)\][^.]*\./g;

  // Card prose only: drop model sentences that justify the S/R tag.
  function stripTagNotes(text) {
    return String(text || '').replace(TAG_JUSTIFICATION_RE, '').trim();
  }

  // Reviewer notes ("[Verify before sharing: ...]") are pulled out of displayed prose and listed once
  // in Limitations, without internal block hashes or PF-nnn fact ids.
  const VERIFY_NOTE_RE = /[ \t]*\[(Sentence withheld\.\s*)?Verify before sharing:\s*([^\]]*)\]/gi;

  function cleanVerifyNote(note) {
    let t = String(note || '');
    // Block ids may carry a "B-" prefix ("blocks B-401385acc7e8, B-40a886547f32").
    t = t.replace(/\s*\((?:source )?blocks?\s+(?:B-)?[0-9a-f]{8,}[^)]*\)/gi, '');
    t = t.replace(/(?:\band\s+|,\s*)?(?:\bsource\s+)?\bblocks?\s+(?:B-)?[0-9a-f]{8,}(?:\s*(?:,|and)\s*(?:B-)?[0-9a-f]{8,})*/gi, '');
    t = t.replace(/(?:,\s*)?\bB-[0-9a-f]{10,}\b/g, '');
    t = t.replace(/(?:\band\s+|,\s*|\/\s*)?\b(?:PF|RG|CE|ER|EV)-\d+(?:\s*[/,]\s*(?:(?:PF|RG|CE|ER|EV)-)?\d+)*/g, '');
    // Internal document block ids ("(DOC-ab8b...-B-efa7...)" or bare "DOC-...") mean nothing to a task team.
    t = t.replace(/\s*\(DOC-[A-Za-z0-9-]+(?:\s*(?:,|;|and)\s*DOC-[A-Za-z0-9-]+)*\)/g, '');
    t = t.replace(/(?:\band\s+|,\s*)?(?:\bsource\s+)?\b(?:block\s+)?DOC-[A-Za-z0-9-]*(?:\.\.\.|\u2026)?/gi, '');
    // Collapse orphan slashes left between removed IDs ("/ /", "and /", "against /").
    t = t.replace(/(?:\s*\/\s*){2,}/g, ' ');
    t = t.replace(/(?:^|\s)\/(?=\s*(?:[,.;:)]|$))/g, '');
    // A connector left behind by a removed id ("Check and the...", "Check / against...", "Check against that...") is dropped.
    t = t.replace(/^(\s*(?:Check|See|Compare|Confirm))\s+(?:(?:and|\/|,|;)\s+)+/i, '$1 ');
    t = t.replace(/^(\s*(?:Check|See|Compare|Confirm))\s+(?:against|in|of|from|with|to)\s+(?=(?:that|whether|if)\b)/i, '$1 ');
    t = t.replace(/\b(against|and|in|of|from|with|to)\s+\/\s+/gi, '$1 ');
    // A lead clause left with no object ("Check  and :") is dropped.
    t = t.replace(/^\s*(?:Check|See|Compare)(?:\s|,|and|\/)*:\s*/i, '');
    t = t.replace(/\(\s*\)/g, '').replace(/\s{2,}/g, ' ').replace(/\s+([,.;:])/g, '$1').trim();
    return t ? t.charAt(0).toUpperCase() + t.slice(1) : '';
  }

  // Parenthetical internal evidence ids in prose ("(PF-008, PF-010)", "(RG-001)") are dropped from display.
  const INTERNAL_IDS_RE = /[ \t]*\((?:PF|RG|CE|ER|EV)-\d+(?:\s*(?:,|;|and)\s*(?:PF|RG|CE|ER|EV)-\d+)*\)/g;

  // Removes reviewer notes from one string; cleaned notes go to sink (deduplicated, first-seen order).
  function extractVerifyNotes(text, sink) {
    let value = String(text || '');
    if (/\((?:PF|RG|CE|ER|EV)-\d/.test(value)) value = value.replace(INTERNAL_IDS_RE, '');
    if (value.indexOf('[') < 0) return value;
    let found = false;
    const out = value.replace(VERIFY_NOTE_RE, (m, withheld, note) => {
      found = true;
      const clean = cleanVerifyNote((withheld ? 'Sentence withheld. ' : '') + note);
      const key = clean.toLowerCase();
      if (clean && sink && !sink.some(x => x.toLowerCase() === key)) sink.push(clean);
      return '';
    });
    return found ? out.replace(/[ \t]+$/gm, '') : value;
  }

  // Copy of plain data with every string scrubbed; HTML fields (keys ending in "Html") and functions are kept.
  function scrubDeep(value, sink) {
    if (typeof value === 'string') return extractVerifyNotes(value, sink);
    if (Array.isArray(value)) return value.map(v => scrubDeep(v, sink));
    if (value && typeof value === 'object' && Object.getPrototypeOf(value) === Object.prototype) {
      const out = {};
      Object.keys(value).forEach(key => { out[key] = /Html$/.test(key) ? value[key] : scrubDeep(value[key], sink); });
      return out;
    }
    return value;
  }

  // "Project Appraisal Document (PAD)_v3.docx" -> "Project Appraisal Document (PAD) v3".
  function displayFileName(name) {
    return String(name || '').replace(/^.*[\/]/, '').replace(/\.[A-Za-z0-9]{1,5}$/, '').replace(/_+/g, ' ').replace(/\s{2,}/g, ' ').trim();
  }

  // Display order for normal priorities: High, Medium, Low, then anything else; stable within a level.
  const LEVEL_ORDER = { high: 0, medium: 1, low: 2 };
  // Map Stage 3 1-based priority numbers in "Priority N" / "Priorities N, M" to reordered display ranks.
  function remapPriorityRefs(text, rankMap) {
    if (!text || !rankMap) return text;
    return String(text).replace(
      /\b(Priorit(?:y|ies)\s+)(\d+(?:\s*(?:,|and|&|-|–)\s*\d+)*)/gi,
      (full, prefix, nums) => {
        const hasRange = /[-–]/.test(nums);
        const mapped = nums.replace(/\d+/g, m => String(rankMap[Number(m)] || m));
        if (!hasRange && /^Priorities\b/i.test(prefix)) {
          const listNums = (mapped.match(/\d+/g) || []).map(Number);
          if (listNums.length > 1) {
            listNums.sort((a, b) => a - b);
            const tail = listNums.pop();
            const usesAnd = /\band\b|&/i.test(nums);
            return prefix + (usesAnd ? `${listNums.join(', ')} and ${tail}` : listNums.join(', '));
          }
        }
        return prefix + mapped;
      }
    );
  }

  function orderByLevel(priorities) {
    return (Array.isArray(priorities) ? priorities : []).map((p, index) => ({ p, index }))
      .sort((a, b) => {
        const la = LEVEL_ORDER[String((a.p && a.p.risk_level) || '').trim().toLowerCase()];
        const lb = LEVEL_ORDER[String((b.p && b.p.risk_level) || '').trim().toLowerCase()];
        return ((la === undefined ? 3 : la) - (lb === undefined ? 3 : lb)) || (a.index - b.index);
      });
  }
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  // Stage 2 "## Supplementary FCV Dimensions" (or "## Supplementary Dimensions") bullets
  // ("- **Label:** text" or "- **Label.** text") as smaller checks.
  function parseSupplementaryPoints(markdown) {
    const lines = String(markdown || '').replace(/\r\n?/g, '\n').split('\n');
    const start = lines.findIndex(l => /^#{2,4}\s+supplementary\s+(?:fcv\s+)?dimensions\b/i.test(l.trim()));
    if (start < 0) return [];
    const level = (lines[start].trim().match(/^#+/) || [''])[0].length;
    const out = [];
    for (let i = start + 1; i < lines.length; i++) {
      const line = lines[i].trim();
      const head = line.match(/^(#{1,6})\s/);
      if (head && head[1].length <= level) break;
      const m = line.match(/^[-*+]\s+\*\*(.+?)\*\*\s*:?\s*(.*)$/);
      if (!m) continue;
      const title = m[1].replace(/[:.]\s*$/, '').replace(STAGE_TAG_RE, '').trim();
      const why = m[2].replace(/^:\s*/, '').replace(STAGE_TAG_RE, '').replace(/\*\*/g, '').replace(/\s{2,}/g, ' ').trim();
      if (title) out.push({ title, why });
    }
    return out;
  }

  // "Research run timestamp: 2026-11-07T08:20:40+00:00" -> "7 November 2026" (date part only, no timezone shift).
  function researchDate(brief) {
    const m = String(brief || '').match(/Research run timestamp:\s*(\d{4})-(\d{2})-(\d{2})/i);
    if (!m) return '';
    const month = MONTHS[Number(m[2]) - 1];
    return month ? `${Number(m[3])} ${month} ${m[1]}` : '';
  }

  // Shortens text to at most `max` characters at a word boundary, adding an ellipsis when cut.
  function shortenAtWord(text, max) {
    const value = String(text || '').replace(/\s+/g, ' ').trim();
    if (value.length <= max) return value;
    const cut = value.slice(0, max + 1);
    const space = cut.lastIndexOf(' ');
    const head = (space > 0 ? cut.slice(0, space) : value.slice(0, max)).replace(/[\s,;:.\-]+$/, '');
    return `${head}\u2026`;
  }

  // Limitations provenance lines shared by both routes: uploaded documents and research retrieval date.
  // `unreadClause` opens the unreadable-file sentence (the climate route has no Executive Summary to point to).
  // Climate operationalization judgment: the label and a one-line definition for TTLs.
  const OPS_DEFINITION = 'This asks whether the design turns its climate and FCV intentions into concrete requirements, roles, resources, indicators and triggers.';

  // app.py writes "*Web research for <country> could not be completed ...*" as the whole brief on failure.
  const RESEARCH_FAILED_RE = /^\W*web research\b[^\n]*\bcould not be completed\b/i;
  const RESEARCH_FAILED_NOTE = 'Live web research could not be completed for this run, so no current external sources were used. Check current-context claims against recent sources before sharing.';

  function provenanceLimits(fileNames, researchBrief, unreadClause) {
    const files = (Array.isArray(fileNames) ? fileNames : []).map(displayFileName).filter(Boolean);
    const retrieved = researchDate(researchBrief);
    return [
      files.length ? `Documents uploaded for this run: ${files.join(', ')}. ${unreadClause || 'Where the Executive Summary notes that a document could not be read'}, its content was not used in this screening.` : '',
      retrieved ? `Background research was retrieved on ${retrieved}; events after that date are not reflected.` : '',
    ].filter(Boolean);
  }

  function programmeBasisLimit(ctx) {
    if (!ctx || typeof ctx !== 'object') return '';
    const basis = String(ctx.cpf_basis || '').trim();
    const note = String(ctx.freshness_note || '').trim();
    if (!basis && !note) return '';
    const lead = basis ? `Country strategy basis: ${basis}.` : '';
    return [lead, note, 'Uploaded documents take precedence over automatically retrieved country programme context.'].filter(Boolean).join(' ');
  }

  // Markdown fragment -> one line of plain text (escapes, emphasis and link syntax removed).
  function plainText(text) {
    return String(text || '').replace(/\\(.)/g, '$1').replace(/\[([^\]]*)\]\([^)\s]*\)/g, '$1')
      .replace(/\*\*|__|`/g, '').replace(/\s*-?\s*\b\d+\s+days?\s+ago\b/gi, '').replace(/\s+/g, ' ').trim();
  }

  // Stored research brief -> provider-cited sources: [{title, url, excerpt}], http(s) only, one entry per URL.
  // Collection stops at the model-interpretation part of the brief.
  function researchSources(brief) {
    const out = [];
    const seen = new Set();
    let current = null;
    const lines = String(brief || '').replace(/\r\n?/g, '\n').split('\n');
    for (const line of lines) {
      if (/^\s*#{1,6}\s/.test(line) && /model interpretation/i.test(line)) break;
      const link = line.match(/^\s*[-*+]\s+\[([^\]]+)\]\((\S+)\)(?:\s|$)/);
      if (link) {
        current = null;
        const url = safeUrl(link[2]);
        if (!url || seen.has(url)) continue;
        seen.add(url);
        current = { title: plainText(link[1]) || url, url, excerpt: '' };
        out.push(current);
        continue;
      }
      const quote = line.match(/^\s*>\s?(.*)$/);
      if (quote) {
        if (current && !current.excerpt) current.excerpt = plainText(quote[1]);
        continue;
      }
      if (line.trim() && !/^\s/.test(line)) current = null;
    }
    return out;
  }

  // Plain-text paragraphs for a brief without a source list: headings, quote markers and preambles dropped.
  function researchParagraphs(brief) {
    const paras = String(brief || '').replace(/\r\n?/g, '\n').split(/\n\s*\n+/)
      .map(p => p.split('\n').filter(l => !/^\s*(?:\\?#)+\s/.test(l)).map(l => l.replace(/^\s*>\s?/, '')).join(' '))
      .map(plainText).filter(p => p && !/^Research run timestamp:/i.test(p));
    if (paras.length && /^(?:I'll|I will|Let me)\b/i.test(paras[0])) paras.shift();
    return paras;
  }

  function create(deps) {
    const esc = deps.esc;
    const md = deps.md;
    const boldFirst = deps.boldFirst;
    const timingLabel = deps.timingLabel || (value => value || '');
    const sentenceEnd = deps.sentenceEnd || (text => {
      const match = String(text).match(/[.!?]["')\]]*(?=\s|$)/);
      return match ? match.index + match[0].length : String(text).length;
    });

    function takeSentences(text, count) {
      let rest = String(text || '').trim();
      const out = [];
      while (rest && out.length < count) {
        const end = Math.max(1, sentenceEnd(rest));
        out.push(rest.slice(0, end).trim());
        rest = rest.slice(end).trim();
      }
      return { head: out.join(' '), rest };
    }

    function snapshotBox(paras, label) {
      const list = (Array.isArray(paras) ? paras : splitParagraphs(paras)).map(t => String(t || '').trim()).filter(Boolean);
      if (!list.length) return '';
      const body = list.map(t => {
        const x = takeSentences(stripBold(t), 1);
        return `<p class="fr-sc-ov-text" dir="auto">${esc(x.head)}${x.rest ? ` <span class="fr-sc-ov-rest">${esc(x.rest)}</span>` : ''}</p>`;
      }).join('');
      return `<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">${esc(label || 'Snapshot')}</div>${body}</div>`;
    }

    function prose(body) {
      return splitParagraphs(body).map(p =>
        (/^\s*(?:[-*+]|\d+[.)])\s/m.test(p) || /\*\*|^#|\|/.test(p))
          ? `<div class="fr-md">${md(p)}</div>`
          : `<p dir="auto" class="fr-p">${boldFirst(p)}</p>`).join('');
    }

    function paragraphs(list) {
      return (list || []).map(t => String(t || '').trim()).filter(Boolean)
        .map(t => `<p dir="auto" class="fr-p">${boldFirst(t)}</p>`).join('');
    }

    // Limitations: only the first sentence of a multi-sentence paragraph is bold.
    function limitParagraphs(list) {
      return (list || []).map(t => String(t || '').trim()).filter(Boolean)
        .map(t => takeSentences(t, 1).rest ? `<p dir="auto" class="fr-p">${boldFirst(t)}</p>` : `<p dir="auto" class="fr-p">${esc(t)}</p>`).join('');
    }

    function verifyList(notes) {
      const list = (notes || []).filter(Boolean);
      return list.length ? `<div class="fr-verify"><h3 class="fr-verify-lbl">Points to verify before sharing</h3><p class="fr-p">An automated check flagged these statements for a human look before this note is shared.</p><ul class="fr-verify-list">${list.map(n => `<li dir="auto">${esc(n)}</li>`).join('')}</ul></div>` : '';
    }

    function limitsBox(paras, notes) {
      return `<div class="fr-limits">${limitParagraphs(paras)}${verifyList(notes)}</div>`;
    }

    // Share .html research briefing: intro line plus a list of source links with a one-line excerpt.
    function researchBriefing(brief) {
      const sources = researchSources(brief);
      if (!sources.length) {
        const paras = researchParagraphs(brief);
        return paras.length ? paras.map(t => `<p dir="auto" class="fr-p">${esc(t)}</p>`).join('') : '';
      }
      const date = researchDate(brief);
      const lead = `Public sources retrieved ${date ? `on ${date} ` : ''}to supplement the project documents. These are in addition to the model's wider background knowledge.`;
      const items = sources.map(src => `<li><a href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">${esc(src.title)}</a>${src.excerpt ? `<span class="fr-research-ex" dir="auto">${esc(src.excerpt)}</span>` : ''}</li>`).join('');
      return `<p class="fr-p fr-research-intro">${esc(lead)}</p><ul class="fr-research-list">${items}</ul>`;
    }

    const KIND_LABELS = {
      cpf: 'Country strategy',
      cen: 'Country Engagement Note',
      cpf_summary: 'Country strategy (web)',
      plr: 'Performance and Learning Review',
      pad: 'Project document',
      icr: 'Implementation Completion Report',
      peer_lesson: 'Peer lesson',
    };

    function cleanProgrammeKind(rawKind) {
      const raw = String(rawKind || '').trim();
      if (!raw) return '';
      const mapped = KIND_LABELS[raw.toLowerCase()];
      return mapped || raw.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    }

    function cleanProgrammeTitle(rawTitle, url) {
      let text = plainText(rawTitle).replace(/\s+/g, ' ').trim();
      if (text && text.length % 2 === 0 && /^[0-9A-Fa-f]{16,}$/.test(text)) {
        try {
          const bytes = new Uint8Array(text.length / 2);
          for (let i = 0; i < text.length; i += 2) bytes[i / 2] = parseInt(text.slice(i, i + 2), 16);
          const decoded = new TextDecoder('utf-8', { fatal: true }).decode(bytes).replace(/\s+/g, ' ').trim();
          if (decoded && !/[\x00-\x1f\x7f]/.test(decoded)) text = decoded;
        } catch (e) {}
      }
      const lower = text.toLowerCase();
      const generic = lower === 'world bank document' || lower === 'document' || lower === 'pdf' || lower === 'untitled';
      const isUrlOrHost = !text || generic || /^https?:\/\//i.test(text) || (url && lower === url.toLowerCase()) ||
        (!/\s/.test(text) && text.includes('.') && !/[()[\]]/.test(text));
      if (isUrlOrHost && url) {
        try {
          const parsed = new URL(url);
          let seg = decodeURIComponent((parsed.pathname || '').replace(/\/+$/, '').split('/').pop() || '');
          seg = seg.replace(/\.(pdf|docx?|html?)$/i, '').replace(/[-_]+/g, ' ').trim();
          if (seg && !/^\d+$/.test(seg) && seg.length >= 4) return seg.slice(0, 140);
          if (parsed.hostname) return `World Bank source (${parsed.hostname})`;
        } catch (e) {}
      }
      return text || url;
    }

    function programmeSourcesHtml(ctx) {
      if (!ctx || typeof ctx !== 'object') return '';
      const basis = String(ctx.cpf_basis || '').trim();
      const freshness = String(ctx.freshness_note || '').trim();
      const rawSources = Array.isArray(ctx.sources) ? ctx.sources : [];
      const seen = new Set();
      const items = [];
      for (const src of rawSources) {
        if (!src || typeof src !== 'object') continue;
        const url = safeUrl(src.url);
        if (!url || seen.has(url)) continue;
        seen.add(url);
        const title = cleanProgrammeTitle(src.title, url);
        const kind = cleanProgrammeKind(src.kind);
        const pid = String(src.project_id || '').trim();
        const dt = String(src.date || '').trim();
        const tag = src.is_peer ? 'Peer FCV lesson (illustrative only)' : [kind, pid, dt].filter(Boolean).join(' · ');
        items.push(`<li><a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(title)}</a>${tag ? `<span class="fr-research-ex" dir="auto">${esc(tag)}</span>` : ''}</li>`);
      }
      if (!basis && !items.length) return '';
      const parts = ['<h4 style="margin:12px 0 6px;font-size:13px;color:#002244">World Bank country programme &amp; portfolio context</h4>'];
      if (basis) parts.push(`<p class="fr-p fr-research-intro"><strong>Country strategy basis:</strong> ${esc(basis)}${freshness ? ` (${esc(freshness)})` : ''}</p>`);
      if (items.length) parts.push(`<ul class="fr-research-list">${items.join('')}</ul>`);
      return parts.join('');
    }

    // Numbered section headers; the recorded list feeds the section jump nav.
    function numbering() {
      let n = 0;
      const list = [];
      const h = title => {
        n += 1;
        const num = String(n).padStart(2, '0');
        list.push({ id: `fr-s${num}`, title });
        return `<header class="fr-h1" id="fr-s${num}"><span class="fr-h1-num">${num}</span><h2 class="fr-h1-txt">${esc(title)}</h2></header>`;
      };
      h.list = list;
      return h;
    }

    function toc(list) {
      if (!list || list.length < 2) return '';
      return `<nav class="fr-toc" aria-label="Sections" data-copy-skip>${list.map(s => `<a href="#${s.id}">${esc(s.title)}</a>`).join('')}</nav>`;
    }

    function sub(label) {
      return `<h3 class="fr-h2c">${esc(label)}</h3>`;
    }

    function intro(text) {
      return `<p class="fr-intro">${esc(text)}</p>`;
    }

    function advisory(text) {
      return text ? `<p class="fr-advisory">${esc(text)}</p>` : '';
    }

    function infoBox(label, innerHtml) {
      return `<div class="fr-info">${label ? `<div class="fr-info-lbl">${esc(label)}</div>` : ''}<div class="fr-info-body">${innerHtml}</div></div>`;
    }

    function section(cls, innerHtml) {
      return `<section class="fr-section ${cls}">${innerHtml}</section>`;
    }

    function closing(contactOnly) {
      return `<p class="fr-note fr-closing">${contactOnly ? esc(CONTACT_LINE) : `${esc(CLOSING_LINE)} ${esc(CONTACT_LINE)}`}</p>`;
    }

    function meter(steps, level) {
      if (!level) return '';
      let segments = '';
      for (let i = 1; i <= steps; i++) segments += `<span class="fr-ms${i <= level ? ' fr-c' + i : ''}"></span>`;
      return `<div class="fr-meter" role="img" aria-label="${level} of ${steps}" data-copy-skip>${segments}</div>`;
    }

    // A tile with a `summary` shows that one-sentence judgment instead of a rating label and meter.
    // An `overview` tile (normal route, 2026-11-27) carries the Opening assessment in one coloured box.
    function scoreTile(t) {
      if (Array.isArray(t.paras)) {
        const body = t.paras.map(x => `<p class="fr-sc-ov-text" dir="auto">${esc(stripBold(x.head))}${x.rest ? ` <span class="fr-sc-ov-rest">${esc(stripBold(x.rest))}</span>` : ''}</p>`).join('');
        return `<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">${esc(t.label || 'Summary')}</div>${body}</div>`;
      }
      if (t.overview !== undefined) {
        const rest = t.overviewRest ? ` <span class="fr-sc-ov-rest">${esc(stripBold(t.overviewRest))}</span>` : '';
        return `<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">${esc(t.label || 'Snapshot')}</div><p class="fr-sc-ov-text" dir="auto">${esc(stripBold(t.overview))}${rest}</p></div>`;
      }
      if (t.summary !== undefined) {
        const body = stripBold(String(t.summary || '')).trim();
        return `<div class="fr-sc-tile fr-sc-tile-summary" data-fr-rating="${esc(t.key)}"><div class="fr-sc-label">${esc(t.label)}</div>${body ? `<p class="fr-sc-summary" dir="auto"><strong>Snapshot:</strong> ${esc(body)}</p>` : ''}<div class="fr-sc-def">${esc(t.def)}</div></div>`;
      }
      return `<div class="fr-sc-tile" data-fr-rating="${esc(t.key)}"><div class="fr-sc-label">${esc(t.label)}</div><div class="fr-sc-value">${esc(t.value || 'Not available')}</div>${meter(t.steps, t.level)}${t.level ? `<div class="fr-sc-scale" data-copy-skip><span>${esc(t.lo)}</span><span class="fr-sc-of">${t.level} of ${t.steps}</span><span>${esc(t.hi)}</span></div>` : ''}<div class="fr-sc-def">${esc(t.def)}</div></div>`;
    }

    function scorecard(tiles, count) {
      const tileHtml = tiles.map(scoreTile).join('');
      const summaryMode = tiles.some(t => t.summary !== undefined);
      const overviewMode = tiles.some(t => t.overview !== undefined || Array.isArray(t.paras));
      const pills = (count.pills || []).map(p => `<span class="fr-pill ${p.cls}">${esc(p.text)}</span>`).join('');
      // With priorities, the tile is a jump link to them; the route fills in the section id at the end.
      const linked = Number(count.number) > 0 && !count.nolink;
      const countTag = linked ? `<a class="fr-sc-count fr-sc-count-link" href="#${PRIORITIES_HREF}" aria-label="Go to the priority actions">` : '<div class="fr-sc-count">';
      const countEnd = linked ? '</a>' : '</div>';
      const lead = overviewMode ? OVERVIEW_LEAD : (summaryMode ? SUMMARY_CARD_LEAD : SCORECARD_LEAD);
      return `${count.nolead ? '' : `<p class="fr-sc-lead">${esc(lead)}</p>`}<section class="fr-scorecard${overviewMode ? ' fr-scorecard-ov' : ''}" aria-label="${overviewMode || summaryMode ? 'Assessment summary' : 'Assessment ratings'}">${tileHtml}${countTag}<div class="fr-sc-count-lbl">${esc(count.label)}</div><div class="fr-sc-count-num">${Number(count.number) || 0}</div>${pills ? `<div class="fr-sc-pills">${pills}</div>` : ''}${count.def ? `<div class="fr-sc-count-def">${esc(count.def)}</div>` : ''}${countEnd}</section>`;
    }

    // Rows without a `value` key show the judgment only (no rating pill).
    // Supports optional `eyebrow` (muted taxonomy label above bold `dim` question) and `qualifier` (below).
    function ratingRows(rows) {
      return `<div class="fr-ratings">${rows.map(r => `<div class="fr-rating-row"><div class="fr-rating-meta">${r.eyebrow ? `<div class="fr-rating-eyebrow" style="font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#64748B;margin-bottom:3px">${esc(r.eyebrow)}</div>` : ''}<div class="fr-rating-dim" style="text-transform:none;letter-spacing:0;font-size:13px;color:#002244;line-height:1.4">${esc(r.dim)}</div>${'value' in r ? `<span class="fr-rating-val ${r.cls}">${esc(r.value || 'Not available')}</span>` : ''}${r.def ? `<div class="fr-rating-def">${esc(r.def)}</div>` : ''}${r.qualifier ? `<div class="fr-rating-def" style="margin-top:4px;font-style:italic">${esc(r.qualifier)}</div>` : ''}</div><div class="fr-rating-why">${r.whyHtml || `<p class="fr-p">${'value' in r ? 'No rationale was returned for this rating.' : 'No assessment was returned for this dimension.'}</p>`}</div></div>`).join('')}</div>`;
    }

    function priorityCard(p) {
      // Drafts follow the first draftsAt zones (default: after every zone).
      const zoneHtml = list => list.filter(z => z.html).map(z => `<section class="fr-zone"><h4 class="fr-lbl">${esc(z.label)}</h4>${z.html}</section>`).join('');
      const allZones = p.zones || [];
      const at = Number.isInteger(p.draftsAt) ? p.draftsAt : allZones.length;
      const drafts = (p.drafts || []).filter(d => d.text).map(d => `<section class="fr-draft"><div class="fr-draft-hd"><div class="fr-draft-lbl">${esc(d.label)}</div><button type="button" class="fr-copy" data-copy-skip onclick="${COPY_DRAFT_HANDLER}">Copy</button></div>${d.forText ? `<div class="fr-draft-for">For: ${esc(d.forText)}</div>` : ''}<p dir="auto" class="fr-draft-text">${esc(d.text)}</p></section>`).join('');
      const line = x => x && x.text ? `<p class="fr-cycle"><strong>${esc(x.label || 'When to address')}:</strong> ${esc(x.text)}</p>` : '';
      const topMeta = p.topMetaHtml ? `<div class="fr-pc-topmeta" style="font-size:12px;color:#475569;margin:0 0 10px;padding:6px 10px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:6px">${p.topMetaHtml}</div>` : '';
      const moreHtml = p.moreHtml ? `<details class="fr-disc fr-pc-more" style="margin-top:10px"><summary class="fr-disc-sum" style="font-size:12px;padding:7px 10px"><span>${esc(p.moreLabel || 'Implementation notes and optional follow-up')}</span><span class="fr-disc-chev" aria-hidden="true">${CHEVRON_SVG}</span></summary><div class="fr-disc-body" style="font-size:12.5px;color:#475569;padding:8px 12px">${p.moreHtml}</div></details>` : '';
      // Labelled one-line notes (e.g. the full suggested lead) sit just above the project-cycle line.
      const cycle = (p.lines || []).map(line).join('') + line(p.cycle);
      const meta = p.supHtml ? `<span class="fr-pc-meta">${p.supHtml}</span>` : '';
      const src = Number.isInteger(p.srcIndex) ? ` data-fr-src-index="${p.srcIndex}"` : '';
      return `<details class="fr-pc" id="${p.id}"${src}${p.open ? ' open' : ''}><summary class="fr-pc-hdr"><span class="fr-pc-rank">${p.rank}</span><span class="fr-pc-title">${meta}<span dir="auto" class="fr-pc-title-txt">${esc(p.title)}</span></span><span class="fr-pc-chev" aria-hidden="true">${CHEVRON_SVG}</span></summary><div class="fr-pc-body">${topMeta}${zoneHtml(allZones.slice(0, at))}${drafts}${zoneHtml(allZones.slice(at))}${moreHtml}${cycle}${p.extraHtml || ''}</div></details>`;
    }

    function cards(cardsHtml, count) {
      const tools = count > 1 ? `<div class="fr-cards-tools" data-copy-skip><button type="button" class="fr-expand" data-copy-skip onclick="${EXPAND_ALL_HANDLER}">Expand all</button></div>` : '';
      return `${tools}<div class="fr-cards">${cardsHtml}</div>`;
    }

    // Collapsed disclosure; a positive item count is shown after the summary, e.g. "... to confirm (6)".
    function disclosure(summary, bodyHtml, count, open) {
      const label = Number.isInteger(count) && count > 0 ? `${summary} (${count})` : summary;
      return `<details class="fr-disc"${open ? ' open' : ''}><summary class="fr-disc-sum"><span>${esc(label)}</span><span class="fr-disc-chev" aria-hidden="true">${CHEVRON_SVG}</span></summary><div class="fr-disc-body">${bodyHtml}</div></details>`;
    }

    function checkItems(items) {
      return items.map((it, i) => `<div class="fr-check"><span class="fr-check-num">${String(i + 1).padStart(2, '0')}</span><div><h4 class="fr-check-title">${esc(it.title)}</h4>${it.why ? `<p dir="auto" class="fr-p">${esc(it.why)}</p>` : ''}${it.how ? `<p class="fr-check-how"><strong>How to address:</strong> ${esc(it.how)}</p>` : ''}</div></div>`).join('');
    }

    function pill(text, cls, title) {
      const key = String(text || '').toLowerCase();
      return text ? `<span class="fr-pill ${cls ? esc(cls) : 'fr-pill-' + esc(key)}"${title ? ` title="${esc(title)}"` : ''}>${esc(text)}</span>` : '';
    }

    // Card header meta: segments joined by a middot; the dimension segment carries a class the mobile CSS
    // hides (timing stays visible). Each separator sits inside its own segment, so none is left dangling.
    function metaSegments(list) {
      return (list || []).filter(x => x && x[0]).map((x, i) => `<span class="fr-meta-seg${x[1] ? ' ' + x[1] : ''}">${i ? ' &middot; ' : ''}${x[0]}</span>`).join('');
    }

    // Normal-route priority level pill: level word plus "priority", level colour class.
    function levelPill(level) {
      const key = String(level || '').trim().toLowerCase();
      return key ? pill(`${String(level).trim()} priority`, 'fr-pill-' + key) : '';
    }

    const kit = { esc, md, boldFirst, timingLabel, takeSentences, snapshotBox, prose, paragraphs, limitParagraphs, verifyList, limitsBox, researchBriefing, programmeSourcesHtml, numbering, toc, sub, intro, advisory, infoBox, section, closing, meter, scorecard, ratingRows, priorityCard, cards, disclosure, checkItems, pill, levelPill, metaSegments, stripTagNotes };
    return Object.assign(kit, {
      renderNormal: data => renderNormal(kit, data),
      renderClimate: (reader, opts) => renderClimate(kit, reader, opts),
    });
  }

  // Curated WBG resources (source: output/20261107_normal-guidance-list.json). The three climate reports
  // are pinned on the climate route only; the normal route lists the FCV items in file order (max 7).
  const PINNED_CLIMATE_GUIDANCE = [
    { title: "Maximizing the Peace and Social Dividends of Climate Action", url: "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/maximizing-the-peace-and-social-dividends-of-climate-action", use: "Use this source to identify how climate action can strengthen peace and social outcomes, and where project design can maximize those dividends." },
    { title: "FCV-Sensitive Climate Action Framework", url: "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/framework-for-promoting-fcv-sensitive-climate-action", use: "Use this source to stress-test whether climate action is conflict-sensitive, avoids harm and remains deliverable in fragile settings." },
    { title: "Defueling Conflict", url: "https://www.worldbank.org/en/topic/environment/publication/defueling-conflict-environment-and-natural-resource-management-as-a-pathway-to-peace", use: "Use this source to assess how environmental and natural-resource governance can reduce conflict risks and create incentives for cooperation." },
  ];
  const NORMAL_GUIDANCE = [
    { title: "A World Bank Group Strategy for Engaging in FCV Settings (2026-2030)", url: "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/a-wbg-strategy-for-engaging-in-fcv-settings-2026-2030", use: "The current framework for FCV engagement, built on four shifts: anticipate better, adopt a differentiated approach, deliver as one WBG on jobs, and strengthen the toolkit, partnerships and staffing." },
    { title: "Classification of Fragile and Conflict-Affected Situations", url: "https://www.worldbank.org/en/topic/fragilityconflictviolence/brief/classification-of-fragile-and-conflict-affected-situations", use: "Confirms whether the country is on the current FCS list, which shapes the policy flexibilities and financing that may apply." },
    { title: "Pathways for Peace: Inclusive Approaches to Preventing Violent Conflict", url: "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/pathways-for-peace-inclusive-approaches-to-preventing-violent-conflict", use: "The joint UN and World Bank study on how exclusion drives conflict risk; useful when framing targeting, inclusion and prevention choices." },
    { title: "Environmental and Social Framework", url: "https://www.worldbank.org/en/projects-operations/environmental-and-social-framework", use: "The standards behind risk assessment, stakeholder engagement and grievance arrangements (including ESS1 and ESS10), with links to the supporting good practice notes." },
    { title: "Good Practice Note: Addressing SEA/SH in Human Development Operations", url: "https://thedocs.worldbank.org/en/doc/e2ff01be0f07c82d73bc0c5e7ddf394f-0290032022/original/ESF-Good-Practice-Note-on-Addressing-SEA-SH-in-HD-Operations-First-Edition-September-16-2022.pdf", use: "Advisory guidance on preventing and responding to sexual exploitation, abuse and harassment in health, education and social protection operations." },
    { title: "Good Practice Note: Addressing SEA/SH in Investment Project Financing involving Major Civil Works", url: "https://thedocs.worldbank.org/en/doc/6f3d9ddc6010c4221315dd1282958e41-0290032022/original/SEA-SH-Civil-Works-GPN-Third-Edition-Final-October-12-2022.pdf", use: "Advisory guidance on SEA/SH risk screening, codes of conduct and survivor-centred response where projects finance civil works." },
    { title: "Forced Displacement", url: "https://www.worldbank.org/en/topic/forced-displacement", use: "Bank resources on refugees, internally displaced people and host communities; relevant where returnees or displaced people are among the beneficiaries." },
  ];

  function guideKey(text) {
    return String(text || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  // One guidance entry: title link, curated blurb and an optional "Relevant to this project" line.
  function guideItem(k, g, relHtml) {
    const url = safeUrl(g.url);
    const title = url ? `<a class="fr-guide-title" href="${k.esc(url)}" target="_blank" rel="noopener noreferrer">${k.esc(g.title)}</a>` : `<span class="fr-guide-title">${k.esc(g.title)}</span>`;
    const blurb = String(g.practical_value || g.project_use || g.use || '').trim();
    return `<div class="fr-guide">${title}${blurb ? `<p dir="auto" class="fr-p">${k.esc(blurb)}</p>` : ''}${relHtml ? `<p class="fr-guide-rel">Relevant to this project: ${relHtml}</p>` : ''}</div>`;
  }

  const NORMAL_LIMITATION = 'Findings are based on the text of the project documents and may miss arrangements described elsewhere. Ratings and priorities are advisory and should be confirmed through project and country expertise.';

  const SCORECARD_LEAD = 'The ratings below are a high-level AI assessment based on insights from the project package. They do not reflect a formal WBG or FCV Department designation. Read them as a general guide, alongside the Executive Summary and assessment that follows.';
  const OVERVIEW_LEAD = 'This snapshot is a high-level AI reading of the project package. It does not reflect a formal WBG or FCV Department designation. The full sensitivity and responsiveness assessment follows below.';
  const SUMMARY_CARD_LEAD = 'The summaries below are a high-level AI reading of the project package. They do not reflect a formal WBG or FCV Department designation. Read them as a general guide, alongside the Executive Summary and assessment that follows.';

  function priorityTitle(title) {
    return String(title || 'Priority action').replace(/^\s*Priority\s+\d+\s*(?:[·•:.\-–]\s*)?/i, '').trim() || 'Priority action';
  }

  function countPills(items, keyOf, labels, prefix) {
    const counts = {};
    items.forEach(item => { const k = keyOf(item); if (k) counts[k] = (counts[k] || 0) + 1; });
    return labels.filter(l => counts[l.key]).map(l => ({ text: `${prefix || ''}${counts[l.key]} ${l.text}`, cls: l.cls }));
  }

  // Due-diligence checklist (2026-11-29; 2026-12-30 update): all seven questions, collapsed by default and
  // placed last. New rows show a muted indicative read and one flowing prose paragraph; older saved sessions
  // with Shows / Missing / To check still render.
  function ddChecklistSection(k, dd, h) {
    if (!dd || typeof dd !== 'object') return '';
    const rows = (Array.isArray(dd.dd_checklist) ? dd.dd_checklist : [])
      .filter(r => r && typeof r === 'object' && r.question && r.note).slice(0, 7);
    if (!rows.length) return '';
    const field = (label, text) => text ? `<p dir="auto" class="fr-p fr-dd-field"><strong>${label}:</strong> ${k.esc(text)}</p>` : '';
    const items = rows.map((r, i) => {
      const read = r.read_label ? `<p class="fr-dd-read" dir="auto">Indicative read: ${k.esc(r.read_label)}</p>` : '';
      const body = (r.shows || r.missing || r.check)
        ? field('Shows', r.shows) + field('Missing', r.missing) + field('To check', r.check)
        : `<p dir="auto" class="fr-p">${k.esc(r.note)}</p>`;
      return `<div class="fr-check fr-dd-row"><span class="fr-check-num">${String(i + 1).padStart(2, '0')}</span><div><h4 class="fr-check-title">${k.esc(r.element || '')}</h4><p class="fr-dd-q" dir="auto">${k.esc(r.question)}</p>${read}${body}</div></div>`;
    }).join('');
    const colLabel = String(dd.dd_checklist_column || '').trim();
    const structured = rows.some(r => r.read_label || r.shows || r.missing || r.check);
    const readOrder = [['largely', 'largely addressed'], ['partly', 'partly addressed'], ['not_evident', 'not yet evident'], ['not_material', 'not material']];
    const readCounts = {};
    rows.forEach(r => { if (r.read) readCounts[r.read] = (readCounts[r.read] || 0) + 1; });
    const verdictSummary = readOrder.filter(([key]) => readCounts[key]).map(([key, lbl]) => `${readCounts[key]} ${lbl}`).join(', ');
    const stageSuffix = colLabel ? ` (${colLabel})` : '';
    const countLabel = rows.length === 1 ? '1 FCV Due Diligence area' : `${rows.length} FCV Due Diligence areas`;
    const summaryLabel = verdictSummary
      ? `How this package covers the ${countLabel}${stageSuffix}: ${verdictSummary}`
      : `How this package covers the ${countLabel}${stageSuffix}`;
    const introText = String(dd.dd_checklist_intro || '').trim();
    const defs = String(dd.dd_checklist_read_definitions || '').trim();
    const intro = structured && introText
      ? `<p class="fr-intro">${k.esc(introText)}${defs ? ` <span class="fr-dd-defs">${k.esc(defs)}</span>` : ''}</p>`
      : `<p class="fr-intro">These questions follow the FCV due-diligence review${colLabel ? ` (${k.esc(colLabel)})` : ''}. The notes say what the package shows on each question and where to look; they are not ratings.</p>`;
    const heading = typeof h === 'function' ? h('Due-Diligence Checklist') : '';
    return k.section('fr-dd', heading + k.disclosure(summaryLabel, intro + items, rows.length, false));
  }

  function sectorItemsHtml(k, d) {
    const extra = (Array.isArray(d.sectorAdditional) ? d.sectorAdditional : []).filter(a => a && a.text).slice(0, 2);
    if (!extra.length) return { count: 0, html: '' };
    const fmtRef = r => {
      const s = String(r || '').trim();
      if (!s) return '';
      return /^(?:p{1,2}\.|page\b|para\b|pad\b|section\b|annex\b)/i.test(s) ? s : `p.${s}`;
    };
    const items = extra.map(a => {
      const src = Array.isArray(a.sources) && a.sources.length ? `<span class="fr-sector-src">Guidance: ${k.esc(a.sources[0])}</span>` : '';
      const ref = fmtRef(a.page_ref);
      return `<li dir="auto">${k.esc(a.text)}${ref ? ` <span class="fr-sector-ref">(${k.esc(ref)})</span>` : ''}${src}</li>`;
    }).join('');
    return { count: extra.length, html: `<ul class="fr-sector-list">${items}</ul>` };
  }

  // Merged collapsed section combining additional sector considerations (when present) and automated
  // document consistency checks ("Points to check in the document"). Nothing renders when both are empty.
  function additionalChecksSection(k, d, h) {
    const provLine = String(d.sectorProvenance || '').trim();
    const sector = provLine ? sectorItemsHtml(k, d) : { count: 0, html: '' };
    const rawDocs = Array.isArray(d.docChecks) ? d.docChecks : (Array.isArray(d.documentChecks) ? d.documentChecks : []);
    const docs = rawDocs.filter(dc => dc && typeof dc === 'object' && String(dc.finding || '').trim());
    const total = sector.count + docs.length;
    if (!total) return '';
    let inner = '';
    if (sector.count) {
      inner += k.sub('Additional sector considerations')
        + `<p class="fr-note fr-sector-line" dir="auto">${k.esc(provLine)}</p>`
        + sector.html;
    }
    if (docs.length) {
      inner += k.sub('Points to check in the document')
        + `<p class="fr-intro">A light automated check of the uploaded document for things worth confirming - placeholders, empty fields, or values that do not match. This is not the main analysis, just a checklist.</p>`
        + docs.map(dc => {
          const why = String(dc.why_it_matters || dc.whyItMatters || '').trim();
          const where = String(dc.where || '').trim();
          return `<div class="fr-doc-check" style="margin:0 0 11px"><p dir="auto" style="font-weight:700;color:#002244;margin:0 0 3px">${k.esc(String(dc.finding || '').trim())}</p>${why ? `<p dir="auto" style="margin:0 0 3px">${k.esc(why)}</p>` : ''}${where ? `<p dir="auto" style="margin:0;color:#6b7280;font-size:12px">Where: ${k.esc(where)}</p>` : ''}</div>`;
        }).join('');
    }
    const parts = [
      sector.count ? `${sector.count} sector` : '',
      docs.length ? `${docs.length} document` : '',
    ].filter(Boolean).join(' \u00b7 ');
    const discLabel = parts ? `Additional checks and considerations \u00b7 ${parts}` : 'Additional checks and considerations';
    const heading = typeof h === 'function' ? h('Additional Checks and Considerations') : '';
    return k.section('fr-additional-checks', heading + k.disclosure(discLabel, inner, total, false));
  }

  // Quiet single provenance line kept inside Priority Actions when sector lens ran without extra items.
  function sectorProvenanceOnlyHtml(k, d) {
    const line = String(d.sectorProvenance || '').trim();
    if (!line) return '';
    const extra = (Array.isArray(d.sectorAdditional) ? d.sectorAdditional : []).filter(a => a && a.text);
    return extra.length ? '' : `<p class="fr-note fr-sector-line" dir="auto">${k.esc(line)}</p>`;
  }

  // Executive summary and Detailed note views (readout restructure, editorial rules 2026-12-04). The tab
  // handler is self-contained so the Share .html export keeps working tabs.
  const VIEW_TAB_HANDLER = "var a=this.closest('.fr-readout'),v=this.getAttribute('data-fr-tab'),t=this;Array.prototype.forEach.call(a.querySelectorAll('[data-fr-view]'),function(x){x.hidden=x.getAttribute('data-fr-view')!==v});Array.prototype.forEach.call(a.querySelectorAll('[data-fr-tab]'),function(b){b.setAttribute('aria-selected',String(b===t))})";
  const BASIS_JUDGMENT = "Sensitivity and responsiveness judgments are the tool's own, not an official WBG classification, and this note is not a compliance, eligibility, adequacy or clearance decision.";
  const BASIS_ABSENCE = 'Where the note says something is missing, it means it was not found in the documents supplied.';

  function viewTabs(k) {
    const tab = (key, label, on) => `<button type="button" class="fr-view-tab" role="tab" data-fr-tab="${key}" aria-selected="${on}" onclick="${VIEW_TAB_HANDLER}">${k.esc(label)}</button>`;
    return `<div class="fr-view-tabs" role="tablist" aria-label="Readout views" data-copy-skip>${tab('summary', 'Executive summary', true)}${tab('detail', 'Detailed note', false)}</div>`;
  }

  // Grey basis line at the end of the detailed note: provenance, the standard judgment and absence sentences,
  // run notices and the contact line. Statements flagged for a human check stay visible here.
  function basisLine(k, lines, verifyNotes) {
    const text = lines.map(t => String(t || '').trim()).filter(Boolean).join(' ');
    return `<section class="fr-section fr-basis-sec"><p class="fr-note fr-basis" dir="auto">${k.esc(text)} ${k.esc(CONTACT_LINE)}</p>${k.verifyList(verifyNotes)}</section>`;
  }

  const FCV_GLOSSARY_ITEMS = [
    ['FCV Due Diligence', 'A structured approach to assessing whether operations adequately reflect their FCV context and associated risks, including their design, implementation arrangements and potential unintended effects. The Screener provides AI-assisted inputs to this process; formal review conclusions remain the responsibility of designated reviewers.'],
    ['FCV Sensitivity', 'The extent to which an operation\'s design and implementation reflect its FCV context, manage relevant risks and avoid exacerbating fragility, conflict or violence.'],
    ['FCV Responsiveness', 'The extent to which an operation intentionally contributes to addressing FCV drivers or strengthening resilience, where relevant to its objectives and the country context.'],
  ];

  function fcvGlossaryHtml(k) {
    const rows = FCV_GLOSSARY_ITEMS.map(([t, d]) => `<div class="fr-gloss-item"><dt>${k.esc(t)}</dt><dd>${k.esc(d)}</dd></div>`).join('');
    return `<p class="fr-note fr-gloss-note">Explanatory summaries for readers; not official WBG policy definitions.</p><dl class="fr-gloss-grid">${rows}</dl>`;
  }

  function guidanceAndSources(k, guidesHtml, researchHtml) {
    const body = guidesHtml + (researchHtml ? `<div class="out-body fr-research-body">${researchHtml}</div>` : '');
    const gloss = `<section class="fr-section fr-glossary">${k.disclosure('Key FCV terms and definitions', fcvGlossaryHtml(k), FCV_GLOSSARY_ITEMS.length, false)}</section>`;
    return (body ? `<section class="fr-section fr-guidance">${k.disclosure('Guidance and sources', body)}</section>` : '') + gloss;
  }

  // Self-contained jump-and-open handler for priority summary table rows (works in Share .html too).
  const PRIORITY_JUMP_HANDLER = "var c=document.getElementById(this.getAttribute('data-jump'));if(!c)return;c.open=true;c.scrollIntoView({behavior:'smooth'});c.classList.remove('fr-pc-flash');void c.offsetWidth;c.classList.add('fr-pc-flash');setTimeout(function(){c.classList.remove('fr-pc-flash')},1500)";

  // Normal-route "Where" column: the distinct document elements the actions name, in order.
  function priorityWhere(p) {
    const seen = new Set();
    return (Array.isArray(p.actions) ? p.actions : []).map(a => String((a && a.document_element) || '').split(/[,(]/)[0].trim())
      .filter(x => x && !seen.has(x.toLowerCase()) && seen.add(x.toLowerCase())).slice(0, 3).join('; ');
  }

  function prioritySummaryTable(k, ordered) {
    const rows = ordered.map(({ p }, i) => `<tr><td>${i + 1}</td><td dir="auto"><button type="button" class="fr-pri-jump" data-jump="fr-priority-${i + 1}" onclick="${PRIORITY_JUMP_HANDLER}">${k.esc(priorityTitle(p.title))}</button></td><td>${k.levelPill(p.risk_level)}</td><td dir="auto">${k.esc(priorityWhere(p))}</td></tr>`).join('');
    return `<table class="fr-pri-table"><thead><tr><th>#</th><th>Priority action</th><th>Priority</th><th>Where</th></tr></thead><tbody>${rows}</tbody></table>`;
  }

  function beforeReviewLabel(dd) {
    return String((dd && dd.next_review_label) || '').trim() || 'next review';
  }

  const EXEC_SEGUE_PRIORITIES = 'The assessment identifies the following priorities to strengthen design and delivery in this FCV context, for the task team to weigh against scope, feasibility and timing.';
  const EXEC_SEGUE_TIMING = 'The timing below distinguishes issues that may affect decisions at the current milestone from improvements that can reasonably be taken forward later.';

  // Executive summary view shared by both routes: the Snapshot box with the count tile, the numbered
  // priorities (bold title, optional pill, one summary line) and the "Timing and next steps" close.
  function summaryView(k, paras, countTile, items, br, dd, heading) {
    const tile = { key: 'overview', label: 'Snapshot', paras: paras.map(t => k.takeSentences(t, 1)) };
    let html = k.scorecard([tile], countTile);
    if (items.length) {
      html += k.sub(heading)
        + `<p class="fr-sum-segue" dir="auto">${k.esc(EXEC_SEGUE_PRIORITIES)}</p>`
        + `<ol class="fr-sum-pri">${items.map(it => `<li dir="auto"><strong>${k.esc(it.title)}</strong>${it.after || ''}${it.line ? `<span class="fr-sum-pri-text">${k.esc(it.line)}</span>` : ''}</li>`).join('')}</ol>`;
    }
    if (br && String(br.for_review || '').trim()) {
      const detectedLabel = String((dd && dd.next_review_label) || '').trim();
      const detectedAfter = String((dd && dd.after_review_label) || '').trim();
      html += k.sub('Timing and next steps')
        + `<p class="fr-sum-segue" dir="auto">${k.esc(EXEC_SEGUE_TIMING)}</p>`
        + `<div class="fr-timing-grid">`
        + `<div class="fr-timing-card"><strong>Priorities for the current stage</strong>${detectedLabel ? `<span class="fr-timing-sub">${k.esc(detectedLabel)}</span>` : ''}<p dir="auto" class="fr-p">${k.esc(br.for_review)}</p></div>`
        + (String(br.after_approval || '').trim() ? `<div class="fr-timing-card"><strong>Subsequent actions and follow-up</strong>${detectedAfter ? `<span class="fr-timing-sub">${k.esc(detectedAfter)}</span>` : ''}<p dir="auto" class="fr-p">${k.esc(br.after_approval)}</p></div>` : '')
        + `</div>`;
    }
    return `<section class="fr-view fr-view-summary" data-fr-view="summary" role="tabpanel">${html}</section>`;
  }

  function execSummaryView(k, d, ordered, cr, dd) {
    const paras = (cr.summary || []).map(t => String(t || '').trim()).filter(Boolean);
    const countTile = { label: 'Priority actions', number: ordered.length, nolink: true, nolead: true, pills: countPills(ordered.map(x => x.p), p => String(p.risk_level || '').toLowerCase(), [
      { key: 'high', text: 'high priority', cls: 'fr-pill-high' }, { key: 'medium', text: 'medium priority', cls: 'fr-pill-medium' }, { key: 'low', text: 'low priority', cls: 'fr-pill-low' }]) };
    const items = ordered.map(({ p }) => {
      const c = p.concise && typeof p.concise === 'object' ? p.concise : {};
      return { title: String(c.title || '').trim() || priorityTitle(p.title), after: ` ${k.levelPill(p.risk_level)}`, line: String(c.summary || c.why || '').trim() };
    });
    const br = cr.before_review && typeof cr.before_review === 'object' ? cr.before_review : null;
    return summaryView(k, paras, countTile, items, br, dd, 'Priority actions');
  }

  function renderNormal(k, data) {
    const verifyNotes = [];
    const d = scrubDeep(data || {}, verifyNotes);
    const h = k.numbering();
    const s = parseStage3Sections(d.stage3Markdown);
    const priorities = Array.isArray(d.priorities) ? d.priorities.slice(0, 5) : [];
    // Display order only (High, Medium, Low); extras keep the original index for Go Deeper and warnings.
    const ordered = orderByLevel(priorities);
    const reordered = ordered.some((item, idx) => item.index !== idx);
    const rankMap = reordered ? Object.fromEntries(ordered.map((item, idx) => [item.index + 1, idx + 1])) : null;
    const rawCr = d.conciseReadout && typeof d.conciseReadout === 'object' ? d.conciseReadout : {};
    const cr = !rankMap ? rawCr : Object.assign({}, rawCr, {
      review_close: (Array.isArray(rawCr.review_close) ? rawCr.review_close : []).map(t => remapPriorityRefs(t, rankMap)),
      before_review: rawCr.before_review && typeof rawCr.before_review === 'object'
        ? Object.fromEntries(Object.entries(rawCr.before_review).map(([key, val]) => [key, typeof val === 'string' ? remapPriorityRefs(val, rankMap) : val]))
        : rawCr.before_review,
    });
    const rawDd = d.ddChecklist && typeof d.ddChecklist === 'object' ? d.ddChecklist : null;
    const dd = !(rankMap && rawDd) ? rawDd : Object.assign({}, rawDd, {
      dd_checklist: (Array.isArray(rawDd.dd_checklist) ? rawDd.dd_checklist : []).map(r => (r && typeof r === 'object'
        ? Object.assign({}, r, {
            shows: typeof r.shows === 'string' ? remapPriorityRefs(r.shows, rankMap) : r.shows,
            missing: typeof r.missing === 'string' ? remapPriorityRefs(r.missing, rankMap) : r.missing,
            check: typeof r.check === 'string' ? remapPriorityRefs(r.check, rankMap) : r.check,
            note: typeof r.note === 'string' ? remapPriorityRefs(r.note, rankMap) : r.note,
          })
        : r)),
    });
    // Tabs only when the run wrote an executive summary; older runs show the detailed note alone.
    const hasSummary = Array.isArray(cr.summary) && cr.summary.some(t => String(t || '').trim());
    // Ratings stay in the data (ITS parity) but are not displayed.
    let top = d.noticesHtml || '';
    if (dd && dd.review_stage_notice) top += `<p class="fr-note fr-stage-notice" dir="auto">${k.esc(dd.review_stage_notice)}</p>`;

    let html = '';
    // One-sentence paragraphs are not bolded (house style); longer ones keep a bold opening sentence.
    if (s.framing) html += `<div class="fr-note-intro">${k.limitParagraphs(splitParagraphs(stripBold(s.framing)))}</div>`;
    if (priorities.length && d.advisoryText) html += k.advisory(d.advisoryText);
    const rawSummaryParas = (Array.isArray(cr.summary) ? cr.summary : []).map(t => String(t || '').trim()).filter(Boolean);
    const snapshotParas = rawSummaryParas.length ? rawSummaryParas : splitParagraphs(s.snapshot);
    if (s.found) {
      html += k.section('fr-exec', h('Overall Assessment')
        + k.snapshotBox(snapshotParas)
        + (s.leadRest ? k.prose(s.leadRest) : '')
        + (s.context ? k.sub('Operational context') + k.prose(s.context) : '')
        + (s.strengths ? k.sub('Strengths') + k.prose(s.strengths) : '')
        + (s.gaps ? k.sub('Potential gaps') + k.prose(s.gaps) : '')
        + s.other.map(o => (o.heading ? k.sub(o.heading) : '') + k.prose(o.body)).join(''));
    } else if (String(d.stage3Markdown || '').trim()) {
      html += k.section('fr-exec', h('Overall Assessment') + `<div class="fr-md">${k.md(d.stage3Markdown)}</div>`);
    }

    const risk = d.riskExposure || {};
    if (risk.risks_to || risk.risks_from) {
      html += k.section('fr-risk', h('FCV Risk Exposure') + `<div class="fr-pair">`
        + (risk.risks_to ? `<div class="fr-col">${k.sub('Risks to the project')}${k.prose(risk.risks_to)}</div>` : '')
        + (risk.risks_from ? `<div class="fr-col">${k.sub('Risks from the project')}${k.prose(risk.risks_from)}</div>` : '')
        + `</div>`);
    } else if (s.found && s.risk) {
      html += k.section('fr-risk', h('FCV Risk Exposure') + k.prose(s.risk));
    }

    if (d.sensitivitySummary || d.responsivenessSummary) {
      html += k.section('fr-ratings-sec', h('FCV Sensitivity and Responsiveness')
        + k.intro('How well the design fits its FCV context and whether it actively addresses FCV drivers.')
        + k.ratingRows([
          { eyebrow: 'FCV Sensitivity', dim: 'Does the design fit its FCV context and avoid harm?', whyHtml: k.prose(d.sensitivitySummary) },
          { eyebrow: 'FCV Responsiveness · Optional', dim: 'Does the project actively address FCV drivers?', qualifier: 'Not required for every project. Read as an opportunity where context and objectives allow.', whyHtml: d.responsivenessSummary ? k.prose(d.responsivenessSummary) : '' },
        ]));
    }

    if (priorities.length) {
      const n = priorities.length;
      const lead = String(cr.priorities_transition || '').trim();
      const cards = ordered.map(({ p, index }, i) => {
        const actions = Array.isArray(p.actions) ? p.actions : [];
        const actionsHtml = actions.length ? `<ol class="fr-actions">${actions.map(a => `<li>${a.document_element ? `<strong>${k.esc(a.document_element)}:</strong> ` : ''}${k.esc(stripTagNotes(a.guidance))}</li>`).join('')}</ol>` : '';
        const who = [p.who_acts ? `Who acts: ${p.who_acts}` : '', p.resources ? `Resources: ${p.resources}` : ''].filter(Boolean).join(' · ');
        const noteText = stripTagNotes(p.implementation_note || (p.project_cycle && p.project_cycle.primary_text) || '');
        const cycleText = [noteText, who].filter(Boolean).join(' ');
        const cycleLabel = p.implementation_note || who ? 'Implementation note' : ((p.project_cycle && p.project_cycle.primary_label) || 'When to address');
        const sectorTag = Array.isArray(p.sector_cards) && p.sector_cards.length ? '<span class="fr-sector-tag">Informed by sector lens</span>' : '';
        // Timing is the same on every card, so it is no longer shown (2026-12-04).
        const sup = k.metaSegments([[k.levelPill(p.risk_level)], [k.esc(p.fcv_dimension || ''), 'fr-meta-dim'], [sectorTag]]);
        return k.priorityCard({
          id: `fr-priority-${i + 1}`, rank: i + 1, open: i === 0, supHtml: sup, title: priorityTitle(p.title), srcIndex: index,
          zones: [{ label: 'The gap', html: k.prose(stripTagNotes(p.the_gap)) }, { label: 'Why it matters', html: k.prose(stripTagNotes(p.why_it_matters)) },
            { label: 'Suggested actions', html: actionsHtml }],
          drafts: actions.map(a => ({ label: 'Suggested Text', forText: a.document_element || '', text: a.suggested_language || '' })),
          cycle: { label: cycleLabel, text: cycleText },
          extraHtml: typeof d.priorityExtras === 'function' ? d.priorityExtras(p, index) : '',
        });
      }).join('');
      const close = (Array.isArray(cr.review_close) ? cr.review_close : []).map(t => String(t || '').trim()).filter(Boolean);
      const closeHtml = close.length ? `<div class="fr-review-close">${k.sub(`Before the ${beforeReviewLabel(dd)}`)}${k.paragraphs(close)}</div>` : '';
      html += k.section('fr-cards-sec', h('Priority Actions for the Task Team') + (lead ? k.intro(lead) : '')
        + prioritySummaryTable(k, ordered) + k.cards(cards, n) + sectorProvenanceOnlyHtml(k, d) + closeHtml);
    }

    if (d.watchHtml) {
      // One collapsed disclosure; the item count comes from the rendered paragraphs or list items.
      const watchCount = (String(d.watchHtml).match(/<p[\s>]|<li[\s>]/g) || []).length;
      html += k.section('fr-watch', h('Watch List for Supervision')
        + k.disclosure('Points to follow during supervision', d.watchHtml, watchCount || undefined));
    }
    html += additionalChecksSection(k, d, h);
    html += ddChecklistSection(k, dd, h);
    html += d.tailHtml || '';

    // A failed web search leaves only a one-line notice as the brief; say so plainly instead of showing it as sources.
    const researchFailed = RESEARCH_FAILED_RE.test(String(d.researchBrief || ''));
    html += basisLine(k, [
      ...provenanceLimits(d.fileNames, researchFailed ? '' : d.researchBrief, 'Where the note says that a document could not be read'),
      programmeBasisLimit(d.programmeContext),
      researchFailed ? RESEARCH_FAILED_NOTE : '',
      d.partial ? 'This run is partial; some sections may be missing.' : '',
      dd && !(Array.isArray(dd.dd_checklist) && dd.dd_checklist.length) ? (dd.dd_checklist_note || '') : '',
      BASIS_JUDGMENT, BASIS_ABSENCE,
    ], verifyNotes);
    const guides = NORMAL_GUIDANCE.map(g => guideItem(k, g, '')).join('');
    const research = ((d.researchHtml && !researchFailed) ? d.researchHtml : '') + k.programmeSourcesHtml(d.programmeContext);
    html += guidanceAndSources(k, guides, research);
    if (d.detailAnnexHtml) html += String(d.detailAnnexHtml);

    const detail = `${k.toc(h.list)}${html}`;
    if (!hasSummary) return linkPriorities(`<article class="fr-readout fr-route-fcv">${top}${detail}</article>`, h.list);
    return linkPriorities(`<article class="fr-readout fr-route-fcv fr-has-views">${top}${viewTabs(k)}${execSummaryView(k, d, ordered, cr, dd)}<section class="fr-view fr-view-detail" data-fr-view="detail" role="tabpanel" hidden>${detail}</section></article>`, h.list);
  }
  const THEME_QUESTIONS = {
    'Climate risks, design and delivery': 'Does the project address interacting climate and FCV risks in design and delivery?',
    'Wider peace and social dividends': 'Could the project generate wider peace and social benefits, and how could these be strengthened?',
    'Access, inclusion and potential harm': 'Will people benefit fairly, and could delivery create exclusion or harm?',
  };

  // Mirrors _assessment_themes in sector_lenses/climate_verified_render.py (core question -> theme title).
  const CORE_THEME_TITLES = {
    cq1_interaction: 'Climate risks, design and delivery', cq2_maladaptation: 'Climate risks, design and delivery', cq6_adaptive: 'Climate risks, design and delivery',
    cq4_inclusion: 'Access, inclusion and potential harm', cq5_institutions: 'Access, inclusion and potential harm', cq3_dividends: 'Wider peace and social dividends',
    driver_tenure: 'Access, inclusion and potential harm', driver_representation: 'Access, inclusion and potential harm',
    driver_rents: 'Access, inclusion and potential harm', driver_value_chain: 'Access, inclusion and potential harm',
  };

  function coreThemeTitle(q) {
    if (q.question_id === 'cq2-access-path-dependence' || q.question_id === 'cq3-shared-benefit') return 'Access, inclusion and potential harm';
    return CORE_THEME_TITLES[q.theme] || 'Climate risks, design and delivery';
  }

  function climateLabel(value) {
    if (value === 'not_expected') return 'Not expected';
    return String(value || 'unclear').replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
  }

  function climatePillClass(value) {
    if (['strong', 'very_strong', 'high'].includes(value)) return 'fr-rv-strong';
    if (value === 'moderate') return 'fr-rv-moderate';
    if (['limited', 'very_limited'].includes(value)) return 'fr-rv-limited';
    return 'fr-rv-unclear';
  }

  const CONFIDENCE_CLASS = { high: 'fr-pill-conf-high', medium: 'fr-pill-conf-medium', low: 'fr-pill-conf-low' };
  const CONFIDENCE_TITLE = 'How well the documents support this priority';

  function confidencePill(k, confidence, suffix) {
    const key = String(confidence || '').toLowerCase();
    return key ? k.pill(climateLabel(key) + (suffix || ''), 'fr-pill-conf ' + (CONFIDENCE_CLASS[key] || 'fr-pill-conf-medium'), CONFIDENCE_TITLE) : '';
  }

  // Document keys arrive in lower case ("pad - project description"); give them reader casing.
  const DOC_ACRONYMS = ['pad', 'pid', 'pcn', 'pom', 'esmf', 'escp', 'esrs', 'sep', 'rpf', 'rap', 'lmp', 'grm', 'pdo', 'ois', 'dpf', 'mpa', 'cerc', 'piu', 'pmu', 'esf', 'td', 'ir', 'pp', 'ppsd', 'm&e', 'gbv', 'sea', 'sh', 'ipf', 'fcv', 'cpf', 'rra', 'aar', 'isr', 'icr', 'ppa', 'ida', 'ibrd'];
  const SMALL_WORDS = ['and', 'or', 'of', 'the', 'for', 'in', 'to', 'a', 'an', 'on', 'at', 'by', 'with'];

  function titleKey(text) {
    const value = String(text || '').replace(/_/g, ' ').trim();
    if (!value || /[A-Z]/.test(value)) return value;
    let first = true;
    return value.replace(/[a-z0-9&]+/g, word => {
      const out = word === 'pforr' ? 'PforR'
        : DOC_ACRONYMS.includes(word) ? word.toUpperCase()
          : (!first && SMALL_WORDS.includes(word)) ? word
            : word.charAt(0).toUpperCase() + word.slice(1);
      first = false;
      return out;
    });
  }

  function safeUrl(url) {
    const value = String(url || '').trim();
    return !/[\x00-\x1f\x7f]/.test(value) && /^https?:\/\//i.test(value) ? value : '';
  }

  const LEGACY_FALLBACK_OVERVIEW = [
    'The automated Summary could not be independently verified. The operational context and assessment findings provide the available analysis.',
    'Use the ranked operational priorities and points to check as the basis for review. Confirm the stated evidence limitations before relying on the brief.',
  ];
  const FALLBACK_BASIS_NOTE = 'No overall assessment is shown for this run because it could not be checked against the project documents; the findings and priorities are unaffected.';
  // Run telemetry and generic disclaimers never reach the reader (defect 3; caveats are stated once).
  const TELEMETRY_RE = /review snapshot|preview-[0-9a-f]{6,}|\bsnapshot sha|does not constitute/i;

  // "Where in the PAD": the readout's location, else the drafting target in reader casing.
  // Reader sentences that point at sections the detailed note no longer has; display only (the stored
  // reader is unchanged). Mirrors _without_removed_sections in climate_verified_render.py.
  function withoutRemovedSections(text) {
    return String(text || '').replace(/\s*Smaller points to check follow these priorities\./g, '')
      .replace(/;\s*review the assessment findings and points to\s+check below\./g, '.')
      .replace(/\s*Review the assessment findings and points to\s+check below\./g, '').trim();
  }

  function climateWhere(entry, p, draftingAllowed) {
    const where = String((entry && entry.where) || '').trim();
    if (where) return where;
    const cur = draftingAllowed && p.current_document_drafting ? p.current_document_drafting : null;
    if (!cur) return '';
    const section = titleKey(cur.target_section);
    return section || titleKey(cur.target_document);
  }

  // Mirror of climate_verified_render.where_label: the column names the document under review.
  function whereLabel(ctx) {
    const c = ctx && typeof ctx === 'object' ? ctx : {};
    const doc = String(c.document_type || '').toLowerCase();
    const inst = String(c.instrument_type || '').trim().toLowerCase();
    if (doc.includes('program paper')) return 'Where in the Program Paper';
    if (doc.includes('program document') || inst === 'dpf' || inst === 'dpo') return 'Where in the Program Document';
    if (doc.includes('restructuring')) return 'Where in the Restructuring Paper';
    if (doc.includes('project paper') || doc.includes('additional financing') || doc === 'af' || doc === 'af paper') return 'Where in the Project Paper';
    return 'Where in the PAD';
  }

  function renderClimate(k, reader, opts) {
    const verifyNotes = [];
    // Scrubbed copy for display only; the stored reader is never changed.
    const r = reader && typeof reader === 'object' ? scrubDeep(reader, verifyNotes) : {};
    const o = opts || {};
    const h = k.numbering();
    const dd = o.ddChecklist && typeof o.ddChecklist === 'object' ? o.ddChecklist : null;
    const ro = dd && dd.climate_readout && typeof dd.climate_readout === 'object' ? scrubDeep(dd.climate_readout, verifyNotes) : {};
    // Do-no-harm notes computed alongside the reader (never written into it) join the verify list.
    (dd && Array.isArray(dd.protection_notes) ? dd.protection_notes : []).forEach(n => {
      const t = String(n || '').trim();
      if (t && !verifyNotes.some(x => x.toLowerCase() === t.toLowerCase())) verifyNotes.push(t);
    });
    const roByRank = new Map((Array.isArray(ro.priorities) ? ro.priorities : []).filter(x => x && Number.isInteger(Number(x.rank))).map(x => [Number(x.rank), x]));
    const judgments = Array.isArray(r.judgments) ? r.judgments : [];
    const judgment = key => judgments.find(j => j && j.dimension === key) || {};
    const csr = r.climate_sensitivity_rating || {};
    const sens = Object.assign({}, judgment('sensitivity'));
    if (!sens.value && csr.value) sens.value = csr.value;
    const resp = judgment('responsiveness');
    const priorities = (Array.isArray(r.priorities) ? r.priorities : []).slice()
      .sort((a, b) => (Number(a.rank) || 999) - (Number(b.rank) || 999)).slice(0, 5);
    const entryOf = p => roByRank.get(Number(p.rank)) || {};
    const shortTitle = p => String(entryOf(p).title || '').trim() || priorityTitle(p.title);
    // Tabs only when the checklist call wrote an executive summary; older runs show the detailed note alone.
    const summaryParas = (Array.isArray(ro.summary) ? ro.summary : []).map(t => String(t || '').trim()).filter(Boolean);
    const hasSummary = summaryParas.length > 0;

    // Count tile: "3 actions · medium confidence", or one pill per confidence level when mixed.
    const confOrder = ['high', 'medium', 'low'];
    const confCounts = {};
    priorities.forEach(p => { const c = String(p.confidence || '').toLowerCase(); if (confOrder.includes(c)) confCounts[c] = (confCounts[c] || 0) + 1; });
    const confKeys = confOrder.filter(c => confCounts[c]);
    const confPills = confKeys.length === 1 && confCounts[confKeys[0]] === priorities.length
      ? [{ text: `${priorities.length} ${priorities.length === 1 ? 'action' : 'actions'} \u00b7 ${confKeys[0]} confidence`, cls: 'fr-pill-conf ' + CONFIDENCE_CLASS[confKeys[0]] }]
      : confKeys.map(c => ({ text: `${confCounts[c]} ${c} confidence`, cls: 'fr-pill-conf ' + CONFIDENCE_CLASS[c] }));

    let top = o.noticesHtml || '';
    if (dd && dd.review_stage_notice) top += `<p class="fr-note fr-stage-notice" dir="auto">${k.esc(dd.review_stage_notice)}</p>`;

    // 01 Overall Assessment: the generated overview's first paragraph, then Operational context.
    const overview = (Array.isArray(r.summary_overview) ? r.summary_overview : [r.summary_overview]).map(t => String(t || '').trim()).filter(Boolean)
      .filter(t => !LEGACY_FALLBACK_OVERVIEW.includes(t)).filter((t, i, list) => list.indexOf(t) === i);
    let openingParas = [];
    let contextParas = [];
    let fallbackNote = '';
    if (r.summary_overview_status === 'generated' && overview.length) {
      openingParas = overview.slice(0, 1);
      contextParas = overview.slice(1, 3);
    } else if (r.reader_contract === 'final-reader-v1') {
      if (String(r.summary_overview || '').trim() || (Array.isArray(r.summary_overview) && r.summary_overview.length)) fallbackNote = FALLBACK_BASIS_NOTE;
    } else {
      const paras = splitParagraphs(r.executive_readout);
      openingParas = paras.slice(0, 1);
      contextParas = paras.slice(1, 2);
    }
    const execStrengths = (Array.isArray(r.executive_strengths) ? r.executive_strengths : []).map(t => String(t || '').trim()).filter(Boolean);
    const execGaps = (Array.isArray(r.executive_gaps) ? r.executive_gaps : []).map(t => String(t || '').trim()).filter(Boolean);
    const working = (Array.isArray(r.existing_responses) ? r.existing_responses : []).map(x => x && String(x.description || '').trim()).filter(Boolean).slice(0, 4);
    const gaps = (Array.isArray(r.summary_gaps) ? r.summary_gaps : []).map(x => x && String(x.text || '').trim()).filter(Boolean).slice(0, 5);
    const themeList = Array.isArray(r.assessment_themes) ? r.assessment_themes : [];
    const findingsId = 'fr-s02';
    const strengthsParas = execStrengths.length ? execStrengths : working;
    const gapsParas = execGaps.length ? execGaps : gaps;

    const detailSnapshotParas = summaryParas.length ? summaryParas : openingParas;
    let html = '';
    if (priorities.length && o.advisoryText) html += k.advisory(o.advisoryText);
    html += k.section('fr-exec', h('Overall Assessment')
      + k.snapshotBox(detailSnapshotParas)
      + (contextParas.length ? k.sub('Operational context') + k.paragraphs(contextParas) : '')
      + (strengthsParas.length ? k.sub('Strengths') + k.paragraphs(strengthsParas) : '')
      + (gapsParas.length ? k.sub('Potential gaps') + k.paragraphs(gapsParas) : ''));

    // 02 Assessment Findings: the core questions word for word, each closing with its related priorities.
    const rankIndex = new Map();
    priorities.forEach((p, i) => { const n = Number(p.rank); if (Number.isInteger(n) && !rankIndex.has(n)) rankIndex.set(n, i + 1); });
    const themes = themeList.map(t => {
      const question = t.question || THEME_QUESTIONS[t.title] || t.title || '';
      const findings = Array.isArray(t.findings) ? t.findings : [];
      const paras = Array.isArray(t.paragraphs) && t.paragraphs.length ? t.paragraphs : [findings.map(f => f.text || '').join(' ')];
      const ranks = Array.isArray(t.priority_ranks) ? t.priority_ranks : [];
      const links = ranks.map(n => rankIndex.get(n)).filter(Boolean).map(n => `<a href="#fr-priority-${n}" onclick="var d=document.getElementById('fr-priority-${n}');if(d)d.open=true;">${n}</a>`).join(' &middot; ');
      return `<div class="fr-theme"><h3 class="fr-theme-q">${k.esc(question)}</h3>${k.paragraphs(paras)}${links ? `<p class="fr-theme-links">Related priorities: ${links}</p>` : ''}</div>`;
    }).join('');
    if (themes) html += k.section('fr-themes', h('Assessment Findings') + `<div class="fr-themes-stack">${themes}</div>`);

    // 03 Climate and FCV Sensitivity and Responsiveness.
    const ops = judgment('operationalization');
    const rel = judgment('relevance');
    const notes = [rel.value ? `<p dir="auto" class="fr-p"><strong>Climate relevance (${k.esc(climateLabel(rel.value))}):</strong> ${k.esc(rel.rationale || '')}</p>` : '',
      ops.value ? `<p dir="auto" class="fr-p"><strong>Operational readiness (${k.esc(climateLabel(ops.value))}):</strong> ${k.esc(OPS_DEFINITION)} ${k.esc(ops.rationale || '')}</p>` : ''].join('');
    html += k.section('fr-ratings-sec', h('Climate and FCV Sensitivity and Responsiveness')
      + k.intro('How well the design manages interacting climate and FCV risks and uses opportunities for wider peace and social dividends.')
      + k.ratingRows([
        { eyebrow: 'Climate and FCV Sensitivity', dim: 'Does the design manage climate-FCV risks and avoid harm?', whyHtml: k.paragraphs([sens.rationale || sens.description]) },
        { eyebrow: 'Climate and FCV Responsiveness · Optional', dim: 'Could the design generate wider peace and social dividends?', qualifier: 'Not required for every project. Read as an opportunity where context and objectives allow.', whyHtml: (resp.rationale || resp.description) ? k.paragraphs([resp.rationale || resp.description]) : '' },
      ]) + (notes ? `<div style="margin-top:12px">${k.disclosure('Supporting dimensions: climate relevance and operational readiness', notes)}</div>` : ''));

    // 04 Ranked Operational Priorities: lead, summary table, cards, then the before-review close.
    const statement = withoutRemovedSections((r.priority_summary && r.priority_summary.statement) || '');
    if (priorities.length) {
      const n = priorities.length;
      const rows = priorities.map((p, i) => `<tr><td>${i + 1}</td><td dir="auto"><button type="button" class="fr-pri-jump" data-jump="fr-priority-${i + 1}" onclick="${PRIORITY_JUMP_HANDLER}">${k.esc(shortTitle(p))}</button></td><td dir="auto">${k.esc(climateWhere(entryOf(p), p, o.draftingAllowed))}</td><td>${confidencePill(k, p.confidence)}</td></tr>`).join('');
      const table = `<table class="fr-pri-table"><thead><tr><th>#</th><th>Operational priority</th><th>${k.esc(whereLabel(r.operation_context))}</th><th>Confidence</th></tr></thead><tbody>${rows}</tbody></table>`;
      const cards = priorities.map((p, i) => {
        const rank = i + 1;
        const paras = splitParagraphs(stripTagNotes(p.narrative));
        let splitAt = paras.length > 1 ? 1 : paras.length;
        if (paras.length > 2) {
          const actionIdx = paras.findIndex((para, idx) => idx >= 1 && (
            /^(?:In the|The)\s+(?:PAD|PID|PCN|Project Paper|Program Paper|task team|team)\b/i.test(para) ||
            /\b(?:task team|team)\s+(?:should|could|can)\b/i.test(para) ||
            /^(?:Embed|Establish|Add|Include|Strengthen|Ensure|Update|Develop|Build|Require|Screen|Integrate|Clarify|Define|Revise)\b/.test(para)
          ));
          if (actionIdx >= 1) splitAt = actionIdx;
        }
        const why = paras.length ? paras.slice(0, splitAt) : [p.limitation];
        const act = paras.length > splitAt ? paras.slice(splitAt) : (paras.length > 1 ? paras.slice(1) : [p.minimum_action || p.decision]);
        const cur = o.draftingAllowed && p.current_document_drafting ? p.current_document_drafting : null;
        const opd = o.draftingAllowed && p.operational_instrument_drafting ? p.operational_instrument_drafting : null;
        const where = climateWhere(entryOf(p), p, o.draftingAllowed);
        const target = cur ? [titleKey(cur.target_document), titleKey(cur.target_section)].filter(Boolean).join(', ') : '';
        const leadText = String(p.responsible_function || '').trim().replace(/\.+$/, '');
        const norm = t => String(t || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        const visible = paras.map(norm).filter(Boolean);
        const visibleText = visible.join(' ');
        const shown = [];
        const fresh = text => {
          const v = norm(text);
          if (!v || visible.includes(v) || visibleText.includes(v) || shown.includes(v)) return false;
          shown.push(v);
          return true;
        };
        const practical = [p.caution, p.limitation].map(t => String(t || '').trim()).filter(fresh);
        const optionalText = [p.enhanced_action, p.enhanced_activation].map(t => String(t || '').trim()).filter(Boolean).join(' ');
        const optional = optionalText && fresh(optionalText) ? [optionalText] : [];
        // One implementation note: practical points, any optional follow-up and the suggested lead (Timing dropped).
        const noteText = [...practical, ...optional, leadText ? `Suggested lead: ${leadText}.` : ''].filter(Boolean).join(' ');
        return k.priorityCard({
          id: `fr-priority-${rank}`, rank, open: i === 0, title: shortTitle(p), draftsAt: 2,
          supHtml: [confidencePill(k, p.confidence, ' confidence'), k.esc(where)].filter(Boolean).join(' &middot; '),
          zones: [{ label: 'Why this matters', html: k.paragraphs(why) }, { label: 'What the team could do', html: k.paragraphs(act) }],
          drafts: [cur && { label: 'Suggested Text', forText: target, text: cur.text },
            opd && { label: 'Suggested Text for an operational instrument', forText: [titleKey(opd.target_document), titleKey(opd.target_section)].filter(Boolean).join(', '), text: opd.text }].filter(Boolean),
          cycle: { label: 'Implementation note', text: noteText },
          extraHtml: typeof o.priorityExtras === 'function' ? o.priorityExtras(p, i) : '',
        });
      }).join('');
      const close = (Array.isArray(ro.review_close) ? ro.review_close : []).map(t => String(t || '').trim()).filter(Boolean);
      const closeHtml = close.length ? `<div class="fr-review-close">${k.sub(`Before the ${beforeReviewLabel(dd)}`)}${k.paragraphs(close)}</div>` : '';
      html += k.section('fr-cards-sec', h('Ranked Operational Priorities') + (statement ? k.intro(statement) : '') + table + k.cards(cards, n) + closeHtml);
    } else {
      html += k.section('fr-cards-sec', h('Ranked Operational Priorities') + `<p class="fr-p">${k.esc(withoutRemovedSections(r.recommendation_message) || 'No operational priorities were identified in this assessment.')}</p>`);
    }

    // 05 Watch List for Supervision, optional Additional Checks, then Due-Diligence Checklist last (collapsed).
    const climateWatch = (dd && Array.isArray(dd.watch_list) ? dd.watch_list : []).filter(w => w && w.label && w.text).slice(0, 3);
    if (climateWatch.length) {
      const items = climateWatch.map(w => `<p dir="auto"><strong>${k.esc(w.label)}.</strong> ${k.esc(w.text)}</p>`).join('');
      html += k.section('fr-watch', h('Watch List for Supervision')
        + k.disclosure('Points to follow during supervision', `<div class="normal-fcv-watch-narrative">${items}</div>`, climateWatch.length));
    }
    html += additionalChecksSection(k, o, h);
    html += ddChecklistSection(k, dd, h);

    // Basis line: provenance, withheld-content notes in the run's own words, evidence limits, standard sentences.
    const withheldNotes = [
      r.analysis_status === 'partial' && r.analysis_message ? `Withheld findings: ${String(r.analysis_message).trim()}` : '',
      ['partial', 'incomplete'].includes(r.recommendation_status) ? `Withheld actions: ${String(r.recommendation_message || 'Some proposed actions were withheld because their evidence could not be validated; the number is not recorded for this run.').trim()}` : '',
    ].filter(Boolean);
    const trail = r.evidence_trail || {};
    const limitList = (Array.isArray(trail.limitations) ? trail.limitations : [trail.limitations]).map(t => String(t || '').trim()).filter(Boolean);
    // A run that states it used no live web evidence must not also show a research retrieval date.
    const noLiveWeb = /no live web evidence/i.test(limitList.join(' '));
    const ddNote = dd && !(Array.isArray(dd.dd_checklist) && dd.dd_checklist.length) ? String(dd.dd_checklist_note || '') : '';
    html += basisLine(k, [
      ...provenanceLimits(o.fileNames, noLiveWeb ? '' : o.researchBrief, 'Where a document could not be read'),
      programmeBasisLimit(o.programmeContext), fallbackNote, ...withheldNotes,
      ...limitList.filter(t => !TELEMETRY_RE.test(t)), ddNote, BASIS_JUDGMENT, BASIS_ABSENCE,
    ], verifyNotes);

    // Guidance and sources: pinned reports always show; the stored reader is never changed.
    const server = (Array.isArray(r.guidance_items) ? r.guidance_items : []).filter(g => g && g.title).slice(0, 4);
    const isPinned = g => PINNED_CLIMATE_GUIDANCE.some(c => guideKey(c.title) === guideKey(g.title));
    const guideList = PINNED_CLIMATE_GUIDANCE.map(c => server.find(g => guideKey(g.title) === guideKey(c.title)) || c)
      .concat(server.filter(g => !isPinned(g)));
    const coreQuestions = Array.isArray(r.core_questions) ? r.core_questions : [];
    const shownQuestion = title => {
      const t = themeList.find(x => x && x.title === title);
      return t ? (t.title || '') : '';
    };
    const guides = guideList.map(g => {
      const labels = [];
      if (themes) {
        coreQuestions.filter(q => q && guideKey(q.source) === guideKey(g.title)).forEach(q => {
          const label = shownQuestion(coreThemeTitle(q));
          if (label && !labels.includes(label)) labels.push(label);
        });
      }
      const relLine = labels.length ? `informs the Assessment Findings on ${labels.slice(0, 2).map(l => `<a href="#${findingsId}">${k.esc(l.charAt(0).toLowerCase() + l.slice(1))}</a>`).join(' and on ')}.` : '';
      return guideItem(k, g, relLine);
    }).join('');
    html += guidanceAndSources(k, guides, k.programmeSourcesHtml(o.programmeContext));

    const detail = `${k.toc(h.list)}${html}`;
    if (!hasSummary) return linkPriorities(`<article class="fr-readout fr-route-climate">${top}${detail}</article>`, h.list);
    const countTile = { label: 'Operational priorities', number: priorities.length, nolink: true, nolead: true, pills: confPills };
    const items = priorities.map(p => ({ title: shortTitle(p), line: String(entryOf(p).summary || '').trim() }));
    const summary = summaryView(k, summaryParas, countTile, items, ro.before_review && typeof ro.before_review === 'object' ? ro.before_review : null, dd, 'Operational priorities');
    return linkPriorities(`<article class="fr-readout fr-route-climate fr-has-views">${top}${viewTabs(k)}${summary}<section class="fr-view fr-view-detail" data-fr-view="detail" role="tabpanel" hidden>${detail}</section></article>`, h.list);
  }

  const api = { FCV_SCALE, CLIMATE_SCALE, FOCUS_LABELS, DEFINITIONS, CLOSING_LINE, CHEVRON_SVG, PINNED_CLIMATE_GUIDANCE, NORMAL_GUIDANCE, parseStage3Sections, parseSupplementaryPoints, researchDate, provenanceLimits, programmeBasisLimit, shortenAtWord, researchSources, orderByLevel, stripTagNotes, extractVerifyNotes, cleanVerifyNote, displayFileName, create };
  root.FcvReadout = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
