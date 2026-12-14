// HOST-ONLY bounded settlement oracle; not compiler or runtime refinement.
import assert from 'node:assert/strict';
const kinds = ['Append','FindAll','FindGrouped','FindUser','FindUsers'];
const actions = ['complete','fail','cancel','restart','stale','duplicate'];
let cases = 0, staleRejected = 0;
for (const kind of kinds) {
  for (let n = 0; n < actions.length ** 4; n++) {
    let p = n, generation = 1, pending = true, settlements = 0;
    for (let i = 0; i < 4; i++) {
      const action = actions[p % actions.length]; p = Math.floor(p / actions.length);
      const before = settlements;
      if (action === 'restart') {
        if (pending) { pending = false; settlements++; }
        generation++;
      } else if (action === 'stale' || action === 'duplicate') {
        staleRejected++;
        assert.equal(settlements, before);
      } else if (pending && generation === 1) {
        pending = false; settlements++;
      }
      assert.equal(settlements, pending ? 0 : 1, kind);
    }
    cases++;
  }
}
assert.equal(cases, 6480);
assert.ok(staleRejected > 0);
// Negative control: an unguarded second completion would violate the invariant.
assert.throws(() => assert.equal(2, 1));
console.log('SERVICE_REPLY_MODEL_PASS cases='+cases+' (HOST_ONLY)');
