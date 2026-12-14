// HOST_ONLY: one grouped log lookup linearizes at a single admitted snapshot.
// Distinct occurrence IDs preserve duplicates even when their log contents match.
import assert from 'node:assert/strict';

function* words(length, alphabet) {
  if (length === 0) { yield []; return; }
  for (const first of alphabet)
    for (const tail of words(length - 1, alphabet)) yield [first, ...tail];
}

function run(mutant = '') {
  const keys = ['a', 'b', 'c'];
  let cases = 0, between = 0, duplicates = 0, missing = 0;
  for (const cap of [1, 2, 3])
    for (let n = 0; n <= 4; n++)
      for (const before of words(n, keys))
        for (let m = 0; m <= 2; m++)
          for (const later of words(m, keys))
            for (let cut = 0; cut <= m; cut++)
              for (const query of words(2, keys)) {
                const records = before.map((key, id) => ({key, id}));
                const updates = later.map((key, id) => ({key, id: n + id}));
                // Candidate ring implementation: fixed-capacity overwrite.
                const ring = new Array(cap);
                let cursor = 0, size = 0;
                const append = record => {
                  ring[cursor] = record;
                  cursor = (cursor + 1) % cap;
                  size = Math.min(size + 1, cap);
                };
                const snapshot = () => Array.from({length: size}, (_, i) =>
                  ring[(cursor - size + i + cap) % cap]);
                for (const record of records) append(record);
                const admitted = snapshot();
                const actual = new Map();
                const collect = (key, source) => {
                  let out = source.filter(row => row.key === key).map(row => row.id);
                  if (mutant === 'dedup' && out.length > 1) out = out.slice(0, 1);
                  if (mutant === 'reverse') out.reverse();
                  return out;
                };
                actual.set(query[0], collect(query[0], admitted));
                for (const record of updates.slice(0, cut)) append(record);
                actual.set(query[1], collect(query[1], mutant === 'split' ? snapshot() : admitted));
                for (const record of updates.slice(cut)) append(record);
                if (mutant === 'live')
                  for (const key of query) actual.set(key, collect(key, snapshot()));
                // Independent history oracle does not use the ring or cursor.
                const suffix = records.slice(-cap);
                for (const key of new Set(query)) {
                  const expected = suffix.filter(row => row.key === key).map(row => row.id);
                  assert.deepEqual(actual.get(key), expected,
                    JSON.stringify({mutant, cap, before, later, cut, query, key}));
                  if (expected.length > 1) duplicates++;
                  if (!expected.length) missing++;
                }
                assert.equal(actual.size, new Set(query).size);
                if (cut > 0) between++;
                cases++;
              }
  assert.ok(cases && between && duplicates && missing, 'vacuous coverage');
  return {cases, between, duplicates, missing};
}
const result = run();
for (const mutant of ['split', 'live', 'dedup', 'reverse']) {
  assert.throws(() => run(mutant), {code: 'ERR_ASSERTION'}, 'surviving mutant: ' + mutant);
  console.log('GROUPED_SNAPSHOT_MUTANT_DETECTED ' + mutant);
}
console.log('GROUPED_SNAPSHOT_MODEL_PASS HOST_ONLY ' + JSON.stringify(result));
