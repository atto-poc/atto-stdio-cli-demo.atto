# Receive-only service reference model

HOST_ONLY: 196 reachable abstract states, 7644 checked state/action pairs, 6 rejected mutations, executed in an isolated JavaScript engine. Two correlation slots and two generations per slot; exhaustion fails closed. Covers mailbox-only entry, one serial turn across suspension, guarded access, staging before commit, stale and duplicate staging, unrelated-slot isolation, failed turn and stop. Finite model only: no proof of liveness, arbitrary bounds, real actor code, native memory model, database broker, compiler lowering or guest execution.

Run `node formal/receive_only_model.mjs`. For every atto-source.* compiler, require actual compiled positive inline/attached state + typed mailbox fixtures, negative direct invocation/escaped borrow/suspension fixtures, explicit unsupported diagnostics with no output artifacts, and stepful exact-tree receipts. No backend is promoted on this model alone.
