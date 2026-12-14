// HOST_ONLY reference: logical request settlement, not physical retirement.
import assert from 'node:assert/strict';
const CAP = 2, LIMIT = 3, GENERATIONS = 2;
const types = ['bool', 'rows'];
const initial = { gen: 1, next: 0, pending: [], receipts: [] };
const key = x => `${x.gen}:${x.id}`;
const canonical = s => JSON.stringify(s);
const actions = [...types.map(type => ({ op: 'admit', type })), { op: 'restart' }];
for (let gen = 1; gen <= GENERATIONS; gen++) {
  for (let id = 0; id < LIMIT; id++) {
    for (const type of types) actions.push({ op: 'reply', gen, id, type });
    for (const op of ['cancel', 'fail']) actions.push({ op, gen, id });
  }
}
function step(s, a, mutant = '') {
  const n = structuredClone(s);
  if (a.op === 'admit') {
    if (n.next < LIMIT && (n.pending.length < CAP || mutant === 'capacity')) {
      n.pending.push({ gen: n.gen, id: n.next++, type: a.type });
    }
  } else if (a.op === 'restart') {
    if (n.gen < GENERATIONS) {
      if (mutant !== 'lost-restart') {
        for (const p of n.pending) n.receipts.push({ ...p, outcome: 'cancel' });
      }
      n.pending = []; n.gen++; n.next = 0;
    }
  } else {
    const i = n.pending.findIndex(p =>
      (p.gen === a.gen || mutant === 'stale-generation') &&
      (p.id === a.id || mutant === 'wrong-id') &&
      (a.op !== 'reply' || p.type === a.type || mutant === 'wrong-type'));
    if (i >= 0) {
      n.receipts.push({ ...n.pending[i], outcome: a.op });
      n.pending.splice(i, 1);
    } else if (mutant === 'duplicate') {
      const p = n.receipts.find(p => key(p) === key(a));
      if (p) n.receipts.push({ ...p, outcome: a.op });
    }
  }
  return n;
}
function check(s, a, n) {
  assert.ok(n.pending.length <= CAP);
  assert.ok(n.next <= LIMIT);
  assert.ok(n.pending.every(p => p.gen === n.gen));
  const all = [...n.pending, ...n.receipts];
  assert.equal(new Set(all.map(key)).size, all.length);
  for (let gen = 1; gen <= n.gen; gen++) {
    const count = gen === n.gen ? n.next : all.filter(p => p.gen === gen).length;
    assert.deepEqual(all.filter(p => p.gen === gen).map(p => p.id).sort(),
      Array.from({ length: count }, (_, i) => i));
  }
  // Independent action-specific oracle checks exact admitted/settled identity.
  const found = s.pending.filter(p => key(p) === key(a));
  const valid = found.length === 1 && (a.op !== 'reply' || found[0].type === a.type);
  const added = n.receipts.slice(s.receipts.length);
  assert.deepEqual(n.receipts.slice(0, s.receipts.length), s.receipts);
  if (a.op === 'admit') {
    assert.equal(n.gen, s.gen);
    const allowed = s.next < LIMIT && s.pending.length < CAP;
    assert.equal(n.next, s.next + Number(allowed));
    assert.deepEqual(n.pending, allowed ? [...s.pending, {gen:s.gen,id:s.next,type:a.type}] : s.pending);
    assert.deepEqual(added, []);
  } else if (a.op === 'restart') {
    if (s.gen === GENERATIONS) assert.equal(canonical(n), canonical(s));
    else {
      assert.equal(n.gen, s.gen + 1); assert.equal(n.next, 0);
      assert.deepEqual(n.pending, []);
      assert.deepEqual(added, s.pending.map(p => ({ ...p, outcome: 'cancel' })));
    }
  } else if (!valid) assert.equal(canonical(n), canonical(s));
  else {
    assert.equal(n.gen, s.gen); assert.equal(n.next, s.next);
    assert.deepEqual(added, [{ ...found[0], outcome: a.op }]);
    assert.deepEqual(n.pending, s.pending.filter(p => key(p) !== key(a)));
  }
}
const MAX_DEPTH = 6;
const states = [initial], depths = [0], seen = new Set([canonical(initial)]);
let edges = 0, rejections = 0, settlements = 0;
for (let i = 0; i < states.length; i++) {
  const s = states[i];
  if (depths[i] === MAX_DEPTH) continue;
  for (const a of actions) {
    const n = step(s, a); check(s, a, n); edges++;
    if (canonical(n) === canonical(s)) rejections++;
    if (n.receipts.length > s.receipts.length) settlements++;
    const k = canonical(n);
    if (!seen.has(k)) { seen.add(k); states.push(n); depths.push(depths[i] + 1); }
  }
}
for (const mutant of ['capacity', 'stale-generation', 'wrong-id', 'wrong-type', 'duplicate', 'lost-restart']) {
  let detected = false;
  for (const s of states) {
    for (const a of actions) {
      try { check(s, a, step(s, a, mutant)); }
      catch (e) { if (!(e instanceof assert.AssertionError)) throw e; detected = true; break; }
    }
    if (detected) break;
  }
  assert.ok(detected, `undetected mutant ${mutant}`);
}
assert.ok(rejections > 0 && settlements > 0 && states.length > 100);
console.log(JSON.stringify({ profile:'HOST_ONLY', maxDepth:MAX_DEPTH, states:states.length, edges, rejections, settlements, mutants:6 }));
