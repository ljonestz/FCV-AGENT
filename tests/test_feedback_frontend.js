const assert = require('assert');
const path = require('path');

const FB = require(path.join(__dirname, '..', 'static', 'fcv_feedback.js'));

function createStorage(seed = {}) {
  const store = new Map(Object.entries(seed));
  return {
    getItem(key) { return store.has(key) ? store.get(key) : null; },
    setItem(key, value) { store.set(key, String(value)); },
    removeItem(key) { store.delete(key); },
  };
}

function brokenStorage() {
  return {
    getItem() { throw new Error('blocked'); },
    setItem() { throw new Error('blocked'); },
  };
}

// Fresh run asks.
{
  const s = createStorage();
  assert.strictEqual(FB.stripState('r1', s), 'ask');
}

// After a rating the run is "rated"; other runs are unaffected.
{
  const s = createStorage();
  FB.markRun('r1', 'rating', s);
  assert.strictEqual(FB.stripState('r1', s), 'rated');
  assert.strictEqual(FB.stripState('r2', s), 'ask');
}

// A problem outranks a rating, in either order.
{
  const s = createStorage();
  FB.markRun('r1', 'problem', s);
  assert.strictEqual(FB.stripState('r1', s), 'problem');
  FB.markRun('r1', 'rating', s);
  assert.strictEqual(FB.stripState('r1', s), 'problem');
  const t = createStorage();
  FB.markRun('r9', 'rating', t);
  FB.markRun('r9', 'problem', t);
  assert.strictEqual(FB.stripState('r9', t), 'problem');
}

// A restored session reads the same storage and does not ask again.
{
  const s = createStorage();
  FB.markRun('restored|1', 'rating', s);
  const again = createStorage({ fcv_feedback_runs: s.getItem('fcv_feedback_runs') });
  assert.strictEqual(FB.stripState('restored|1', again), 'rated');
}

// Corrupt or blocked storage degrades to memory without throwing.
{
  assert.strictEqual(FB.stripState('c1', createStorage({ fcv_feedback_runs: '{not json' })), 'ask');
  const b = brokenStorage();
  FB.markRun('b1', 'problem', b);
  assert.strictEqual(FB.stripState('b1', b), 'problem');
}

// The remembered list is capped.
{
  const s = createStorage();
  for (let i = 0; i < 80; i++) FB.markRun('run' + i, 'rating', s);
  assert.strictEqual(JSON.parse(s.getItem('fcv_feedback_runs')).length, 50);
  assert.strictEqual(FB.stripState('run0', s), 'ask');
  assert.strictEqual(FB.stripState('run79', s), 'rated');
}

// Problem payload never carries a rating, even if one was clicked.
{
  const p = FB.buildPayload({
    kind: 'problem', source: 'button', page: 'home', rating: 4,
    problemTypes: ['Other'], description: ' It stopped ', suggestion: '', contact: false,
  });
  assert.ok(!('rating' in p));
  assert.deepStrictEqual(p.problem_types, ['Other']);
  assert.strictEqual(p.description, 'It stopped');
  assert.strictEqual(p.kind, 'problem');
  assert.ok(!('suggestion' in p));
}

// Rating payload never carries problem fields.
{
  const p = FB.buildPayload({
    kind: 'rating', source: 'results_strip', page: 'output', rating: 5,
    problemTypes: ['Other'], description: 'leftover', suggestion: ' more detail ', contact: true,
  });
  assert.strictEqual(p.rating, 5);
  assert.ok(!('problem_types' in p));
  assert.ok(!('description' in p));
  assert.strictEqual(p.suggestion, 'more detail');
  assert.strictEqual(p.contact, true);
  assert.strictEqual(p.source, 'results_strip');
  assert.strictEqual(p.page, 'output');
}

// run_context is omitted when run details are not attached, and trimmed to the allowlist when they are.
{
  const ctx = { mode: 'express', stage: 3, doc_type: 'PAD', instrument: 'IPF', run_id: 'a|1', file_name: 'x.pdf' };
  const off = FB.buildPayload({ kind: 'rating', rating: 3, attach: false, runContext: ctx });
  assert.ok(!('run_context' in off));
  const on = FB.buildPayload({ kind: 'problem', description: 'x', attach: true, runContext: ctx });
  assert.deepStrictEqual(on.run_context, { mode: 'express', stage: '3', doc_type: 'PAD', instrument: 'IPF', run_id: 'a|1' });
  const none = FB.buildPayload({ kind: 'problem', description: 'x', attach: true, runContext: null });
  assert.ok(!('run_context' in none));
}

// Form validity gates the Send button.
{
  assert.strictEqual(FB.formValid({ kind: 'rating', rating: null }), false);
  assert.strictEqual(FB.formValid({ kind: 'rating', rating: 4 }), true);
  assert.strictEqual(FB.formValid({ kind: 'problem', description: '  ', problemTypes: [] }), false);
  assert.strictEqual(FB.formValid({ kind: 'problem', description: '', problemTypes: ['Other'] }), true);
  assert.strictEqual(FB.formValid({ kind: 'problem', description: 'broke', problemTypes: [] }), true);
}

console.log('feedback frontend helpers ok');
