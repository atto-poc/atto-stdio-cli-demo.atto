# V5–V8: proposed adapter contracts (NOT_EXECUTED)

The four new files are Atto target-source, not compiler-qualified programs. No new language keywords are proposed. Reference: [functional application versus continuous pipe](https://github.com/atto-lang/atto-spec/blob/main/language/mixed-endpoint-pipe-v1.md), [typed actor roles](https://github.com/atto-lang/atto-spec/blob/main/language/declared-actor-pipe-signatures-v1.md), [pull/push collections](https://github.com/atto-lang/atto-spec/blob/main/spec/23-pull-push-and-lazy-collections.md).

| V | Admission | Snapshot | Order |
|---|---|---|---|
| V5 functional | Lazy pull, one item at a time | Per matching input | Input FIFO |
| V6 Flow | Explicit single credit, returned on physical processing settlement | Per matching input | Input FIFO |
| V7 pipe | Typed serial stages, one slot per edge, byte and waiter ceilings | Per enrichment admission | FIFO through filtering stages |
| V8 batch | Wait for first line then nonblocking drain to at most 32 / 2 MiB | One DB query and one log-window snapshot per batch | Original input order, including duplicate UUIDs |

V5: the stage factories compose lazy streams, not tasks. `|>` never silently pumps or awaits. `map_async` requires a susp callback; the terminal await owns the pull loop. Failed callbacks abort without discarding errors.

V6: `Flow.from_stream` owns an exclusive reader. `request(1)` must not suspend; admission needs one valid outstanding credit; invalid/overflow credits fail without mutation. Terminal signals use the existing four-way Result<Option<T>, Option<E>> wire contract; proposed next_or_fail maps COMPLETE to None, NEXT to Some, ERROR/CANCELLED to a typed error (never a silent EOF). Filtered items return credit, not output. Completion drains already committed output, not late reads. Scope watches tail failure during idle stdin and output.

V7: `receives` and `emits` types exactly match each adjacent edge. The candidate `await emit` spelling expresses cooperative downstream pressure; actual effect/emit spelling needs spec/compiler reconciliation. Explicit `spawns` and `susp` effects, actor-safe typed read-only query refs (proposed checked clone_ref operation under a short critical-read guard; initialization occurs before activation), serial per-stage scheduling, owned payloads, no escaped mutable loans. Scope must transactionally wire all edges before releasing source demand, supervise children and retire all waiters on abort. No assumption of implicit broadcast or automatic closing of stdio. Line sink appends exactly one LF. No unbounded queue between stages.

V8: fixed ceiling 32 items and 2 MiB raw input bytes; invalid framing fails closed. For sparse stdin, wait only for first line; use an atomic immediate-read probe for subsequent ready lines. EOF flushes partial batch. Strict typed decoder validates all batch lines before querying, filters before collecting IDs, preserves duplicate occurrences and input order. Use contiguous UUID columns with separate variable-length string storage; no allocation/zero-GC claim. Deduplication applies to SQL query parameters only. Prepared `IN (?,...)` placeholder count is derived from bounded unique keys; no UUID interpolation. One query returns a keyed map, validated for canonical UUIDs and bounded values. One owned grouped log snapshot per batch; missing key maps to empty list. Apply matched-only after both lookups. Enforce aggregate live graph byte budget (including copied snapshots/serialization) and typed oversize failure. Batch-level error may suppress an otherwise valid prefix of that batch, unlike per-event variants; prior committed stdout cannot roll back. Partial physical stdout writes require separate outcome handling.

All variants must reject unavailable adapters before executable emission. Tests are host-only reference checks, not real guest execution or production fairness/rotation/security proofs.
