/* Document classification state for the browser: upload notice, confirm step wording and the
   label that exports carry. The server detects markings (fcv_classification.py); this module
   only keeps the levels it reports, never any document text. */
(function (root) {
  'use strict';

  var LEVELS = ['public', 'official_use', 'confidential', 'strictly_confidential'];
  var LABELS = {
    public: 'Public',
    official_use: 'Official Use Only',
    confidential: 'Confidential',
    strictly_confidential: 'Strictly Confidential'
  };
  var NOTICE_PUBLIC = 'Upload public documents only.';
  var POSIT_DEFAULT_LEVEL = 'official_use';

  var state = { allowInternal: false, notice: '', files: {}, session: '' };

  function rank(level) { return LEVELS.indexOf(level); }

  function labelFor(level) { return LABELS[level] || ''; }

  function setPolicy(allowInternal, notice) {
    state.allowInternal = allowInternal === true;
    state.notice = typeof notice === 'string' ? notice : '';
  }

  function noticeText() {
    return state.allowInternal ? state.notice : (state.notice || NOTICE_PUBLIC);
  }

  function record(name, level, override) {
    if (!name) return;
    state.files[name] = { level: LEVELS.indexOf(level) >= 0 ? level : 'unknown', override: override === true };
  }

  function forget(name) { delete state.files[name]; }

  function resetFiles() { state.files = {}; state.session = ''; }

  /* Level restored from a saved session; kept until new uploads change the answer. */
  function setSessionLevel(level) { state.session = LEVELS.indexOf(level) >= 0 ? level : ''; }

  function highestLevel() {
    var best = '';
    var names = Object.keys(state.files);
    for (var i = 0; i < names.length; i += 1) {
      var level = state.files[names[i]].level;
      if (rank(level) > rank(best)) best = level;
    }
    if (rank(state.session) > rank(best)) best = state.session;
    return best;
  }

  /* Label for exports. Posit (internal documents allowed): the highest marking, else Official Use
     Only. Elsewhere: only an internal marking that was confirmed through the confirm step. */
  function currentLabel() {
    var level = highestLevel();
    if (state.allowInternal) return labelFor(level || POSIT_DEFAULT_LEVEL);
    return rank(level) >= rank('official_use') ? labelFor(level) : '';
  }

  function sessionLevel() {
    var level = highestLevel();
    return level || (state.allowInternal ? POSIT_DEFAULT_LEVEL : '');
  }

  function overrideConfirmed() {
    return Object.keys(state.files).some(function (name) { return state.files[name].override; });
  }

  function needsConfirm(cls) {
    return !!(cls && cls.needs_confirm === true);
  }

  function confirmMessage(cls) {
    var level = cls && cls.level;
    var label = (cls && cls.label) || labelFor(level) || 'classification';
    if (level === 'strictly_confidential') {
      return 'This file carries a Strictly Confidential marking. Strictly Confidential documents must not be uploaded. ' +
        'Continue only if the marking does not apply to this document.';
    }
    var article = /^[AEIOU]/i.test(label) ? 'an ' : 'a ';
    return 'This file carries ' + article + label + ' marking. Only public documents can be uploaded here. ' +
      'Continue only if the marking does not apply to this document.';
  }

  var CONFIRM_BUTTON = 'The marking does not apply';

  /* Prefix for plain-text copies. */
  function withLabel(text) {
    var label = currentLabel();
    return label ? label + '\n\n' + text : text;
  }

  var api = {
    LEVELS: LEVELS,
    CONFIRM_BUTTON: CONFIRM_BUTTON,
    labelFor: labelFor,
    setPolicy: setPolicy,
    noticeText: noticeText,
    record: record,
    forget: forget,
    resetFiles: resetFiles,
    setSessionLevel: setSessionLevel,
    highestLevel: highestLevel,
    currentLabel: currentLabel,
    sessionLevel: sessionLevel,
    overrideConfirmed: overrideConfirmed,
    needsConfirm: needsConfirm,
    confirmMessage: confirmMessage,
    withLabel: withLabel
  };

  root.FCVClassification = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
