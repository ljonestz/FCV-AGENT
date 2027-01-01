/* Feedback pill (every page) and one-line rating strip under the final readout.
   Self-contained: mounts its own DOM, talks to api/feedback (relative URLs, the app is served
   under a sub-path on Posit Connect) and renders nothing when the feature is disabled.
   The strip lives in its own host element, a SIBLING after #act-area (the last output container,
   below the follow-on question box), so nothing that Copy, Share .html or the Word/HTML downloads
   serialise can include it. */
(function (root) {
  'use strict';

  var RATING_QUESTION = 'How useful is the FCV Project Screener in helping you integrate FCV sensitivity into your operational work?';
  var SCALE = ['Not useful', 'Slightly', 'Moderately', 'Very', 'Extremely'];
  var PROBLEM_HINT = "Please don't paste document text.";
  var PROBLEM_TYPES = ['Error or crash', 'Output looks wrong', 'Slow or stuck', 'Download / export', 'Other'];
  var RUNS_KEY = 'fcv_feedback_runs';
  var RUNS_CAP = 50;
  var memoryRuns = [];

  // ── Pure helpers (exported for node tests) ──────────────────────────────────

  function readRuns(storage) {
    var raw = null;
    try { raw = storage && storage.getItem(RUNS_KEY); } catch (e) { raw = null; }
    if (raw) {
      try {
        var parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) return parsed.filter(function (p) { return Array.isArray(p) && p.length === 2; });
      } catch (e) { /* fall through to memory */ }
    }
    return memoryRuns.slice();
  }

  function writeRuns(storage, runs) {
    memoryRuns = runs.slice();
    try { if (storage) storage.setItem(RUNS_KEY, JSON.stringify(runs)); } catch (e) { /* memory copy still holds */ }
  }

  function stripState(runId, storage) {
    if (!runId) return 'ask';
    var runs = readRuns(storage);
    for (var i = 0; i < runs.length; i++) {
      if (runs[i][0] === runId) return runs[i][1] === 'problem' ? 'problem' : 'rated';
    }
    return 'ask';
  }

  function markRun(runId, kind, storage) {
    if (!runId) return;
    var state = kind === 'problem' ? 'problem' : 'rated';
    var runs = readRuns(storage);
    var found = false;
    for (var i = 0; i < runs.length; i++) {
      if (runs[i][0] === runId) {
        found = true;
        if (runs[i][1] !== 'problem') runs[i][1] = state; // a problem outranks a rating
      }
    }
    if (!found) runs.push([runId, state]);
    if (runs.length > RUNS_CAP) runs = runs.slice(runs.length - RUNS_CAP);
    writeRuns(storage, runs);
  }

  function cleanContext(ctx) {
    var out = {};
    ['mode', 'stage', 'doc_type', 'instrument', 'run_id', 'model_fallback'].forEach(function (k) {
      if (ctx && ctx[k] !== undefined && ctx[k] !== null && String(ctx[k]) !== '') out[k] = String(ctx[k]).slice(0, 120);
    });
    return out;
  }

  /* form: {kind, source, page, rating, problemTypes, description, suggestion, contact, attach, runContext} */
  function buildPayload(form) {
    var f = form || {};
    var payload = {
      kind: f.kind === 'problem' ? 'problem' : 'rating',
      source: f.source === 'results_strip' ? 'results_strip' : 'button',
      page: f.page === 'output' ? 'output' : 'home',
      contact: !!f.contact
    };
    var suggestion = String(f.suggestion || '').trim();
    if (suggestion) payload.suggestion = suggestion;
    if (payload.kind === 'problem') {
      payload.problem_types = Array.isArray(f.problemTypes) ? f.problemTypes.slice() : [];
      payload.description = String(f.description || '').trim();
    } else if (f.rating !== undefined && f.rating !== null) {
      payload.rating = Number(f.rating);
    }
    if (f.attach && f.runContext) {
      var rc = cleanContext(f.runContext);
      if (Object.keys(rc).length) payload.run_context = rc;
    }
    return payload;
  }

  function formValid(form) {
    var f = form || {};
    if (f.kind === 'problem') {
      return !!(String(f.description || '').trim() || (f.problemTypes && f.problemTypes.length));
    }
    return typeof f.rating === 'number' && f.rating >= 1 && f.rating <= 5;
  }

  var api = {
    stripState: stripState,
    markRun: markRun,
    buildPayload: buildPayload,
    formValid: formValid,
    RATING_QUESTION: RATING_QUESTION,
    SCALE: SCALE,
    PROBLEM_TYPES: PROBLEM_TYPES
  };

  // ── Browser part ────────────────────────────────────────────────────────────

  if (typeof document === 'undefined') {
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    return;
  }

  var state = { enabled: false, ready: null, pill: null, pop: null, strip: null, ctx: null, uid: 0, scrollBound: false, dismissedRun: null, shownRun: null };

  function store() {
    try { return root.localStorage; } catch (e) { return null; }
  }

  function el(html) {
    var t = document.createElement('div');
    t.innerHTML = html;
    return t.firstElementChild;
  }

  function currentPage() {
    var p = document.getElementById('analysis-panel');
    return p && p.style.display !== 'none' ? 'output' : 'home';
  }

  function scaleHtml() {
    return '<div class="fcv-fb-scale" role="group" aria-label="Usefulness, 1 to 5">' + SCALE.map(function (s, i) {
      return '<button type="button" data-v="' + (i + 1) + '" aria-pressed="false">' + (i + 1) + '<small>' + s + '</small></button>';
    }).join('') + '</div>';
  }

  function ratingBody(n, hasCtx, showContact) {
    return '<div class="fcv-fb-q" id="fcv-fb-q' + n + '">' + RATING_QUESTION + '</div>' + scaleHtml() +
      '<div class="fcv-fb-more" hidden>' +
      '<label class="fcv-fb-l" for="fcv-fb-s' + n + '">How could we improve the screener? <span class="fcv-fb-note">(optional)</span></label>' +
      '<textarea id="fcv-fb-s' + n + '" data-f="suggestion" maxlength="2000"></textarea>' +
      (hasCtx ? '<label class="fcv-fb-check"><input type="checkbox" data-f="attach"> Attach run details (stage, document type, build). Your document text is never sent.</label>' : '') +
      (showContact ? '<label class="fcv-fb-check"><input type="checkbox" data-f="contact"> You can contact me about this</label>' : '') +
      '</div>';
  }

  function problemBody(n, hasCtx) {
    return '<div><span class="fcv-fb-l">What went wrong?</span><div class="fcv-fb-chips" role="group" aria-label="Problem type">' +
      PROBLEM_TYPES.map(function (k) { return '<button type="button" class="fcv-fb-chip" aria-pressed="false">' + k + '</button>'; }).join('') + '</div></div>' +
      '<div><label class="fcv-fb-l" for="fcv-fb-d' + n + '">What happened? <span class="fcv-fb-note">' + PROBLEM_HINT + '</span></label><textarea id="fcv-fb-d' + n + '" data-f="description" maxlength="2000"></textarea></div>' +
      '<div><label class="fcv-fb-l" for="fcv-fb-s' + n + '">Any suggestion to improve the screener? <span class="fcv-fb-note">(optional)</span></label><textarea id="fcv-fb-s' + n + '" data-f="suggestion" maxlength="2000"></textarea></div>' +
      (hasCtx ? '<label class="fcv-fb-check"><input type="checkbox" data-f="attach" checked> Attach run details (stage, document type, build). Your document text is never sent.</label>' : '') +
      '<label class="fcv-fb-check"><input type="checkbox" data-f="contact"> You can contact me about this</label>';
  }

  /* Wire a form living inside `box`. opts: {kind, source, onSent(kind), footNote, sendLabel} */
  function wireForm(box, opts) {
    var form = { kind: opts.kind, source: opts.source, rating: null, problemTypes: [] };
    var send = box.querySelector('[data-send]');
    var err = box.querySelector('.fcv-fb-err');

    function read() {
      form.page = currentPage();
      form.runContext = state.ctx;
      var d = box.querySelector('[data-f="description"]');
      var s = box.querySelector('[data-f="suggestion"]');
      var c = box.querySelector('[data-f="contact"]');
      var a = box.querySelector('[data-f="attach"]');
      form.description = d ? d.value : '';
      form.suggestion = s ? s.value : '';
      form.contact = !!(c && c.checked);
      form.attach = !!(a && a.checked);
    }
    function refresh() { read(); send.disabled = !formValid(form); }

    box.querySelectorAll('.fcv-fb-scale button').forEach(function (b) {
      b.addEventListener('click', function () {
        form.rating = Number(b.getAttribute('data-v'));
        box.querySelectorAll('.fcv-fb-scale button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        var more = box.querySelector('.fcv-fb-more');
        if (more) more.hidden = false;
        refresh();
      });
    });
    box.querySelectorAll('.fcv-fb-chip').forEach(function (c) {
      c.addEventListener('click', function () {
        var on = c.getAttribute('aria-pressed') !== 'true';
        c.setAttribute('aria-pressed', String(on));
        var name = c.textContent;
        form.problemTypes = form.problemTypes.filter(function (t) { return t !== name; });
        if (on) form.problemTypes.push(name);
        refresh();
      });
    });
    box.querySelectorAll('textarea,input[type=checkbox]').forEach(function (i) {
      i.addEventListener('input', refresh);
      i.addEventListener('change', refresh);
    });

    send.addEventListener('click', function () {
      read();
      if (!formValid(form)) return;
      send.disabled = true;
      var label = send.textContent;
      send.textContent = 'Sending…';
      err.hidden = true;
      var runId = state.ctx && state.ctx.run_id;
      var failed = function (msg) {
        err.textContent = msg;
        err.hidden = false;
        send.textContent = label;
        send.disabled = false;
      };
      var req;
      try {
        req = root.fetch('api/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(buildPayload(form))
        });
      } catch (e) { failed('Could not send your feedback. Please try again.'); return; }
      req.then(function (res) {
        if (res.ok) return null;
        return res.json().then(function (d) { return (d && d.error) || ('Server error ' + res.status); }, function () { return 'Server error ' + res.status; });
      }).then(function (msg) {
        if (msg) { failed(msg); return; }
        markRun(runId, form.kind, store());
        opts.onSent(form.kind);
      }, function () { failed('Could not send your feedback. Please try again.'); });
    });
    refresh();
    return form;
  }

  function thanksHtml(kind, inRun) {
    var line = kind === 'problem'
      ? (inRun ? "Thanks, we've logged the problem. You won't be asked to rate this run." : "Thanks, we've logged the problem.")
      : 'Your rating helps us show whether the screener is useful.';
    return '<div class="fcv-fb-thanks" role="status"><b>Thank you, sent.</b><span>' + line + '</span></div>';
  }

  // ── Popover (pill) ──────────────────────────────────────────────────────────

  function popHead(back) {
    return '<div class="fcv-fb-pop-h">' + (back ? '<button class="fcv-fb-back" type="button" data-back>← Back</button>' : '<span>Feedback</span>') +
      '<button class="fcv-fb-x" type="button" data-close aria-label="Close feedback">×</button></div>';
  }

  function runHandledState() {
    return state.ctx ? stripState(state.ctx.run_id, store()) : 'ask';
  }

  function showChoice() {
    var noRating = runHandledState() === 'problem';
    state.pop.innerHTML = popHead(false) +
      '<button class="fcv-fb-choice" type="button" data-go="p"><span class="fcv-fb-ico p" aria-hidden="true">!</span><span><b>Report a problem</b><small>Something broke, looked wrong or got stuck</small></span></button>' +
      (noRating ? '' : '<button class="fcv-fb-choice" type="button" data-go="r"><span class="fcv-fb-ico r" aria-hidden="true">★</span><span><b>Rate the screener</b><small>Tell us how useful it is and what to improve</small></span></button>');
    wirePop();
    focusFirst();
  }

  function showPopForm(kind) {
    var n = ++state.uid;
    var hasCtx = !!state.ctx;
    if (kind === 'problem') {
      state.pop.innerHTML = popHead(true) + '<b class="fcv-fb-title">Report a problem</b>' + problemBody(n, hasCtx) +
        '<div class="fcv-fb-err" role="alert" hidden></div>' +
        '<div class="fcv-fb-row"><span class="fcv-fb-note">Anonymous unless you tick contact</span><button class="fcv-fb-send" type="button" data-send disabled>Send report</button></div>';
    } else {
      state.pop.innerHTML = popHead(true) + ratingBody(n, hasCtx, true) +
        '<div class="fcv-fb-err" role="alert" hidden></div>' +
        '<div class="fcv-fb-row"><span class="fcv-fb-note">Anonymous unless you tick contact</span><button class="fcv-fb-send" type="button" data-send disabled>Send</button></div>';
    }
    wirePop();
    wireForm(state.pop, {
      kind: kind,
      source: 'button',
      onSent: function (k) {
        state.pop.innerHTML = popHead(false) + thanksHtml(k, !!state.ctx);
        wirePop();
        focusFirst();
        refreshStrip();
      }
    });
    focusFirst();
  }

  function wirePop() {
    state.pop.querySelectorAll('[data-close]').forEach(function (b) { b.onclick = closePop; });
    state.pop.querySelectorAll('[data-back]').forEach(function (b) { b.onclick = showChoice; });
    state.pop.querySelectorAll('[data-go]').forEach(function (b) {
      b.onclick = function () { showPopForm(b.getAttribute('data-go') === 'p' ? 'problem' : 'rating'); };
    });
  }

  function focusFirst() {
    var f = state.pop.querySelector('button,textarea,input');
    if (f) f.focus();
  }

  function openPop() {
    showChoice();
    state.pop.hidden = false;
    state.pill.setAttribute('aria-expanded', 'true');
    focusFirst();
  }

  function closePop() {
    state.pop.hidden = true;
    state.pill.setAttribute('aria-expanded', 'false');
    state.pill.focus();
  }

  function mountPill() {
    if (state.pill) return;
    var wrap = el('<div id="fcv-feedback-root" class="fcv-fb-root" data-feedback-ui="1">' +
      '<div class="fcv-fb-pop" id="fcv-fb-pop" role="dialog" aria-label="Feedback" hidden></div>' +
      '<button class="fcv-fb-pill" type="button" aria-expanded="false" aria-controls="fcv-fb-pop">' +
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>Feedback or report a bug</button></div>');
    document.body.appendChild(wrap);
    state.pill = wrap.querySelector('.fcv-fb-pill');
    state.pop = wrap.querySelector('.fcv-fb-pop');
    state.pill.addEventListener('click', function () { if (state.pop.hidden) openPop(); else closePop(); });
    state.pop.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') { ev.stopPropagation(); closePop(); }
    });
  }

  // ── Results strip ───────────────────────────────────────────────────────────

  function stripHost() {
    if (state.strip && state.strip.isConnected) return state.strip;
    // Last thing on the output page: after the follow-on and next-step areas. Falls back to the
    // readout container if the page lacks #act-area.
    var anchor = document.getElementById('act-area') || document.getElementById('stage-disp');
    if (!anchor) return null;
    var host = document.createElement('section');
    host.id = 'fcv-feedback-strip';
    host.className = 'fcv-fb-strip';
    host.setAttribute('aria-label', 'Rate this run');
    host.setAttribute('data-feedback-ui', '1');
    anchor.insertAdjacentElement('afterend', host); // sibling AFTER the output containers, never inside them
    state.strip = host;
    return host;
  }

  function stripRate() {
    var host = stripHost();
    if (!host) return;
    var n = ++state.uid;
    host.innerHTML = '<div class="fcv-fb-pop-h"><span>Quick feedback</span><button class="fcv-fb-x" type="button" data-dismiss aria-label="Close feedback">\u00d7</button></div>' +
      ratingBody(n, true, true) +
      '<div class="fcv-fb-err" role="alert" hidden></div>' +
      '<div class="fcv-fb-row"><span></span><button class="fcv-fb-send" type="button" data-send disabled>Send</button></div>' +
      '<div class="fcv-fb-foot"><span>Takes five seconds. Anonymous unless you tick contact.</span><span>Something not right? <button class="fcv-fb-link" type="button" data-prob>Report a problem</button></span></div>';
    host.querySelector('[data-prob]').onclick = stripProblem;
    host.querySelector('[data-dismiss]').onclick = dismissStripPopup;
    wireForm(host, { kind: 'rating', source: 'results_strip', onSent: function (k) { stripThanks(k); } });
  }

  function stripProblem() {
    var host = stripHost();
    if (!host) return;
    var n = ++state.uid;
    host.innerHTML = '<div class="fcv-fb-row"><b class="fcv-fb-title">Report a problem with this run</b><div style="display:flex;gap:8px;align-items:center"><button class="fcv-fb-back" type="button" data-cancel>Cancel</button><button class="fcv-fb-x" type="button" data-dismiss aria-label="Close feedback">\u00d7</button></div></div>' +
      problemBody(n, true) +
      '<div class="fcv-fb-err" role="alert" hidden></div>' +
      '<div class="fcv-fb-row"><span class="fcv-fb-note">The rating is hidden while you report a problem.</span><button class="fcv-fb-send" type="button" data-send disabled>Send report</button></div>';
    host.querySelector('[data-cancel]').onclick = stripRate;
    host.querySelector('[data-dismiss]').onclick = dismissStripPopup;
    wireForm(host, { kind: 'problem', source: 'results_strip', onSent: function (k) { stripThanks(k); } });
    var first = host.querySelector('.fcv-fb-chip');
    if (first) first.focus();
  }

  function stripThanks(kind) {
    var host = stripHost();
    if (!host) return;
    host.innerHTML = '<div class="fcv-fb-pop-h"><span>Feedback</span><button class="fcv-fb-x" type="button" data-dismiss aria-label="Close feedback">\u00d7</button></div>' + thanksHtml(kind, true);
    host.querySelector('[data-dismiss]').onclick = dismissStripPopup;
    setTimeout(function () { if (host && host.isConnected) host.classList.remove('fcv-fb-in'); }, 2200);
  }

  function dismissStripPopup() {
    state.dismissedRun = (state.ctx && state.ctx.run_id) || '__current__';
    if (state.strip && state.strip.isConnected) {
      state.strip.classList.remove('fcv-fb-in');
      state.strip.hidden = true;
    }
  }

  function revealStripPopup() {
    if (!state.strip || !state.strip.isConnected || !state.ctx) return;
    var rid = state.ctx.run_id || '__current__';
    if (state.dismissedRun === rid || state.shownRun === rid) return;
    state.shownRun = rid;
    state.strip.hidden = false;
    requestAnimationFrame(function () { if (state.strip) state.strip.classList.add('fcv-fb-in'); });
  }

  function bindStripScroll() {
    if (state.scrollBound || typeof root.addEventListener !== 'function') return;
    state.scrollBound = true;
    root.addEventListener('scroll', function () {
      if (!state.ctx || currentPage() !== 'output') return;
      var rid = state.ctx.run_id || '__current__';
      if (state.dismissedRun === rid || state.shownRun === rid) return;
      var doc = document.documentElement;
      var maxScroll = Math.max(1, (doc.scrollHeight || 0) - (root.innerHeight || 0));
      var threshold = Math.min(360, maxScroll * 0.35);
      if ((root.scrollY || 0) > threshold) revealStripPopup();
    }, { passive: true });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && state.strip && state.strip.classList.contains('fcv-fb-in')) dismissStripPopup();
    });
  }

  /* After a pill submission the strip must not keep asking for a handled run. */
  function refreshStrip() {
    if (!state.strip || !state.strip.isConnected || !state.ctx) return;
    var s = stripState(state.ctx.run_id, store());
    if (s === 'problem') stripThanks('problem');
    else if (s === 'rated') stripThanks('rating');
  }

  function showResultsStrip(ctx) {
    var run = cleanContext(ctx);
    return Promise.resolve(state.ready || init()).then(function () {
      if (!state.enabled) return false;
      state.ctx = run;
      if (state.pill) state.pill.hidden = true;
      if (state.pop) state.pop.hidden = true;
      if (stripState(run.run_id, store()) !== 'ask') { hideResultsStrip(true); return false; }
      var host = stripHost();
      if (!host) return false;
      state.shownRun = null;
      stripRate();
      host.classList.remove('fcv-fb-in');
      host.hidden = true;
      bindStripScroll();
      return true;
    }).catch(function () { return false; });
  }

  function hideResultsStrip(keepCtx) {
    if (state.strip && state.strip.isConnected) {
      state.strip.classList.remove('fcv-fb-in');
      state.strip.hidden = true;
      state.strip.innerHTML = '';
    }
    if (keepCtx !== true) {
      state.ctx = null;
      if (state.pill) state.pill.hidden = false;
    }
  }

  function init() {
    if (state.ready) return state.ready;
    var p;
    try {
      p = root.fetch('api/feedback/status', { cache: 'no-store' });
    } catch (e) { p = Promise.reject(e); }
    state.ready = p.then(function (res) { return res.ok ? res.json() : { enabled: false }; })
      .then(function (d) {
        state.enabled = !!(d && d.enabled === true);
        if (state.enabled) mountPill();
      })
      .catch(function () { state.enabled = false; });
    return state.ready;
  }

  api.init = init;
  api.showResultsStrip = showResultsStrip;
  api.hideResultsStrip = hideResultsStrip;
  root.FCVFeedback = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
