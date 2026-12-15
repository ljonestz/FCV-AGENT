const assert = require('assert');
const path = require('path');

const C = require(path.join(__dirname, '..', 'static', 'fcv_classification.js'));

// Off-Posit default: public-only notice, no label.
C.setPolicy(false, '');
assert.strictEqual(C.noticeText(), 'Upload public documents only.');
assert.strictEqual(C.currentLabel(), '');
assert.strictEqual(C.sessionLevel(), '');

// Posit default: Official Use Only when nothing is marked; empty notice stays empty.
C.setPolicy(true, '');
assert.strictEqual(C.noticeText(), '');
C.setPolicy(true, 'Notice text.');
assert.strictEqual(C.noticeText(), 'Notice text.');
assert.strictEqual(C.currentLabel(), 'Official Use Only');
assert.strictEqual(C.sessionLevel(), 'official_use');

// Highest marking wins and follows removals.
C.record('a.pdf', 'official_use', false);
C.record('b.pdf', 'confidential', false);
C.record('c.pdf', 'public', false);
assert.strictEqual(C.highestLevel(), 'confidential');
assert.strictEqual(C.currentLabel(), 'Confidential');
C.forget('b.pdf');
assert.strictEqual(C.currentLabel(), 'Official Use Only');
C.forget('a.pdf');
assert.strictEqual(C.currentLabel(), 'Public');
C.resetFiles();

// An overridden Strictly Confidential file still labels outputs Strictly Confidential.
C.record('x.pdf', 'strictly_confidential', true);
assert.strictEqual(C.currentLabel(), 'Strictly Confidential');
assert.strictEqual(C.overrideConfirmed(), true);
C.forget('x.pdf');
assert.strictEqual(C.overrideConfirmed(), false);

// A restored session level keeps the label, and a higher new upload raises it.
C.resetFiles();
C.setSessionLevel('confidential');
assert.strictEqual(C.currentLabel(), 'Confidential');
C.record('y.pdf', 'strictly_confidential', true);
assert.strictEqual(C.currentLabel(), 'Strictly Confidential');
C.resetFiles();
assert.strictEqual(C.currentLabel(), 'Official Use Only');

// Off Posit the label appears only for an internal marking that was confirmed.
C.setPolicy(false, '');
C.record('p.pdf', 'public', false);
assert.strictEqual(C.currentLabel(), '');
C.record('o.pdf', 'official_use', true);
assert.strictEqual(C.currentLabel(), 'Official Use Only');
C.resetFiles();

// Confirm wording.
assert.strictEqual(
  C.confirmMessage({ level: 'strictly_confidential', label: 'Strictly Confidential' }),
  'This file carries a Strictly Confidential marking. Strictly Confidential documents must not be uploaded. ' +
  'Continue only if the marking does not apply to this document.');
assert.ok(C.confirmMessage({ level: 'official_use', label: 'Official Use Only' }).startsWith('This file carries an Official Use Only marking.'));
assert.strictEqual(C.CONFIRM_BUTTON, 'The marking does not apply');
assert.strictEqual(C.needsConfirm({ needs_confirm: true }), true);
assert.strictEqual(C.needsConfirm({ needs_confirm: false }), false);
assert.strictEqual(C.needsConfirm(null), false);

// Copy text starts with the label.
C.setPolicy(true, '');
C.record('z.pdf', 'confidential', false);
assert.strictEqual(C.withLabel('Body.'), 'Confidential\n\nBody.');
C.setPolicy(false, '');
C.resetFiles();
assert.strictEqual(C.withLabel('Body.'), 'Body.');

console.log('classification frontend ok');
