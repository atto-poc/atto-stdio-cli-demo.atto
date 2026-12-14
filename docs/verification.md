# Evidence matrix

Host tests: actual SQLite fixture and bounded small-state exhaustive transition oracle. CI is configured to run host tests, not to assert guest parity.

| Backend | select | actors | tasks | rx |
|---|---|---|---|---|
| Java/GraalVM | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| LLVM | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| .NET AOT | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Forge | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Wasm (hosted adapter) | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Rust | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Cranelift | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| JS (Node adapter) | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Atto self-host | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| HDL / embedded | target-specific unsupported expected; NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |

Require exact fixture SHA, compiler SHA, real compiled guest invocation, stdout/exit/stderr comparison, timeout, denied permissions, EOF cancellation, slow output, log rotation and malformed input. Verify actor/borrow/effect negatives and Rx demand/terminal races. A zero-step job, host-only test, or parser acceptance does not qualify.

Bounded model explores all sequences of append(A), append(B), lookup(A), lookup(B) up to length 6 at capacities 1..3; independent suffix oracle checks eviction and correlation. This is bounded exhaustive verification of the host window model, not a proof of actual runtime concurrency. Future work: model channel credits, cancellation and actor retirement with a formal transition system and verify actual compiler traces.
