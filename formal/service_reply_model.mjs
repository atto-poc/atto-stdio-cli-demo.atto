// HOST_ONLY: bounded correlated reply ledger, not Atto runtime refinement.
import assert from 'node:assert/strict';
const kinds = ['Append', 'FindAll', 'FindGrouped', 'FindUser', 'FindUsers'];
const actions = [
  ['complete', 1], ['complete', 2], ['fail', 1], ['fail', 2],
  ['cancel', 1], ['cancel', 2], ['restart', 0]
];
function transition(s, [op, generation], mutant = '') {
  const next = { ...s, receipts: [...s.receipts] };
  if (op === 'restart') {
    if (next.pending && mutant !== 'lost-restart') {
      next.receipts.push([next.generation, 'cancel']);
    }
    if (next.generation === 1) {
      next.generation = 2;
      next.pending = true;
    } else {
      next.pending = false;
    }
    return next;
  }
  if ((generation === s.generation || mutant === 'stale-generation')
      && (s.pending || mutant === 'duplicate-settlement')) {
    next.receipts.push([s.generation, op]);
    next.pending = false;
  }
  return next;
}
function check(s, action, next) {
  const [op, generation] = action;
  const expected = op === 'restart' ? Number(s.pending)
    : Number(s.pending && generation === s.generation);
  assert.equal(next.receipts.length - s.receipts.length, expected);
  if (expected) {
    assert.deepEqual(next.receipts.at(-1), [s.generation, op === 'restart' ? 'cancel' : op]);
  }
  for (const g of [1, 2]) {
    assert.ok(next.receipts.filter(r => r[0] === g).length <= 1);
  }
  if (op !== 'restart') assert.equal(next.pending, s.pending && expected === 0);
  else assert.equal(next.pending, s.generation === 1);
}
let transitions = 0;
for (const kind of kinds) {
  for (let n = 0; n < actions.length ** 5; n++) {
    let p = n;
    let s = { kind, generation: 1, pending: true, receipts: [] };
    for (let i = 0; i < 5; i++) {
      const action = actions[p % actions.length]; p = Math.floor(p / actions.length);
      const next = transition(s, action);
      check(s, action, next);
      s = next; transitions++;
    }
  }
}
for (const [mutant, trace] of [
  ['stale-generation', [['restart', 0], ['complete', 1]]],
  ['duplicate-settlement', [['complete', 1], ['complete', 1]]],
  ['lost-restart', [['restart', 0]]]
]) {
  assert.throws(() => {
    let s = { generation: 1, pending: true, receipts: [] };
    for (const action of trace) {
      const next = transition(s, action, mutant);
      check(s, action, next); s = next;
    }
  }, assert.AssertionError, mutant);
}
assert.equal(transitions, 420175);
console.log('SERVICE_REPLY_MODEL_PASS transitions='+transitions+' mutants=3 HOST_ONLY');
