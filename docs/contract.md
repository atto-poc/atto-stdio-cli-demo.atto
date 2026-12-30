# Candidate application contract

All nine source styles target the same externally observable semantics, not the same scheduling trace. These APIs are illustrative and require stdlib implementation/admission. See [Atto spec](https://github.com/atto-lang/atto-spec), especially hosted async FS, directional IO, task payloads, and bounded reactive admission.

* One JSON object per line, UUID is a required field, decoded by a strict typed decoder (canonical UUID equality, lowercase output). No extraction of arbitrary UUID substrings yet. Reject malformed JSON/UTF-8, invalid types, duplicate keys and oversize records. Errors terminate nonzero on stderr; previously emitted lines are not rolled back.
* Window N=1..10000, default 100. Tail opens one file snapshot/cursor, reads last N complete lines, seeds cache and continues at exactly the cursor boundary; partial lines wait for newline. Rotation/truncation requires a documented cursor protocol or explicit error, never silent loss. Max line 64 KiB; total retained payloads, snapshots, mailbox credits and pending operations have finite quotas; oversized DB fields fail. No infinite retry. Initial scan uses bounded storage and no unbounded whole-file allocation.
* Ring order is arrival order, duplicates count independently; evict oldest. Snapshot linearizes at log lookup admission; a later append cannot mutate it. SQLite lookup has its own independent read snapshot, not an atomic cross-source transaction. All variants are equivalent for a fixed admitted-log snapshot, not for arbitrary concurrent wall-clock schedules.
* Level filter precedes DB lookup. No match is valid; emit unless matched-only. SQLite uses read-only mode, primary-key indexed canonical UUID, prepared parameter binding, no retry without a deadline. Each input is processed once in order. No historical stdin events are held waiting for future log matches.
* The static selection is explicitly awaited (`await select<T> fair over ... end`) with no default/poll arm. The plan variant awaits `select fair from plan`. `do select` is an immediate probe under the current specification; neither root selection polls. This is a source contract, not executed scheduler evidence. Select variant pauses tail consumption while enrichment/output awaits; kernel/file retention is not a promise of independent live consumption. Bounded fair select prevents log flood from starving input. Actor variants use serial guarded cache updates and an independent database service. The proposed scope adapter owns and supervises a tail follower and propagates failure even when stdin is idle. Actor method notation, attached state, explicit effects, scoped factory and broker interfaces are candidate syntax/API, not implementations.
* Task version starts both lookups before joins. On error, sibling cancellation and physical retirement are mandatory. All captured values require actual ownership/Sendable proof.
* Rx source is exclusive and cold, RELIABLE bounded credit strategy (one outstanding event), no unbounded callback queue. concat_map_async preserves order, one in flight, no implicit suspend in map/filter. A filtered item refunds demand; write completion permits next credit. Follower continues independently. On EOF drain committed input, flush stdout, cancel/join follower, close subscription and DB. Error/cancel settle pending operations, no late NEXT. An error is not a successful completion; diagnostics themselves can fail and require runtime reporting.
* Platform policy: read capability restricted to named files, stdout/stderr only, no network. Missing host adapter or effect/borrow proof must reject, not produce fake success. No claim of rotation support or zero GC until measured/executed.

## Candidate adapters to implement

Process argv and checked stdio, generic `std.fs` read-only tail cursor, generic `std.db.sqlite` readonly connection/statement/bound text/step/column/close, shared strict text-object JSON, source-owned UUID and bounded log window, nominal actor request/reply and structured task scopes, `Observable.from_ch`, lazy `Stream`, explicit Flow credit and continuous actor pipe. The application composes its own log/SQLite actors and enrichment protocol in `src/services.atto`; no backend-specific enrichment broker is required. Hosted data/selection adapters have local execution evidence for the first two variants; the remaining variant runtime/stdlib requirements must still be independently qualified.

V5–V8 specialize admission, snapshot boundaries and failure-prefix semantics as described in [variants-v5-v8.md](variants-v5-v8.md). For the same static SQLite and log snapshot and valid finite input, all nine target the same ordered output. Under live updates, batch snapshots differ; there is no cross-source transaction or scheduling-equivalence guarantee.

## Host oracle data bounds

For the test contract, reject decoded lone Unicode surrogates in any string (including JSON escapes); valid surrogate pairs representing Unicode scalar values are accepted. The candidate SQLite adapter must reject non-text name/email values and fields larger than 64 KiB of UTF-8 each, not silently return no match. The host reference checks SQLite storage class and byte length before returning those fields. This does not bound SQLite's internal work or claim a secure native database adapter. These per-field bounds are additional to the still-required aggregate output, snapshot and pending-operation quotas.

## Reactor-owned diagnostic output

The entry points submit ordinary stderr records without an explicit `await`, following the accepted buffered-output direction in [stdio endpoints](https://github.com/atto-lang/atto-spec/blob/main/language/stdio-channel-endpoints-v1.md). The runtime owns admitted bytes and drains them independently of the producer. Admission may park cooperatively on bounded capacity; this is not a delivery receipt. Normal return from main initiates a bounded shutdown drain of both endpoints, including nonzero application exits. Admission and terminal delivery failures must remain observable through the existing error ABI/runtime failure policy; no silent discard or recursive stderr failure reporting. Explicit pipeline completion and input waits remain unchanged. This is target source, not evidence of compiled guests or reactor wiring.

## Sealed service actors and mailbox requests

`LogCache` and `SQLiteService` each declare exactly one inline `state { ... }`
schema and one runtime-only `receive(ActorMail<T>)` entry. Constructors
initialize state before activation; helpers are private, never callable through
an actor reference. The runtime enters receive via admitted DATA mail only;
neither a direct external invocation of receive nor a public helper is allowed.
The inline schema is equivalent to the spec's out-of-line `define state on actor
Name as { ... }` form; only one schema is allowed.

Source helpers `append`, `logs_for`, `grouped_logs`, `user_for` and `users_for` submit closed nominal messages through the declared actor refs, check admission and await exactly one correlated settlement. An append
acknowledges completed mutation, not just mailbox admission. Grouped reads
produce owned snapshots under one guard, at most 32 keys. Database state retains
the owned service; clone_ref must return an independently owned, generation-
fenced capability before any await, not a state borrow. A batch DB request binds
all UUIDs in one prepared IN query, at most 32 keys, with the existing byte and
storage-class validation. The broker must reject oversize requests before work.

Nominal UnaryRequest<R> messages contain data only. Each match arm must narrow
the authenticated ActorMail to the nominal request before mail.respond_with(R).
This stages a checked reply in a runtime-private correlation slot; it is committed
only when the turn succeeds, never on a failing or cancelled turn. No reply port
is carried in payload data. The exact union narrowing syntax, respond_with and
or_throw, clone_ref and grouped-query broker admission remain candidate APIs.
See the spec's typed actor reply and unary reply sugar proposals.
The scope/runtime must retire each admitted request on success, failure or
cancellation exactly once, reject stale/duplicate completion, and never confuse
a missing row (None) with a failed request. No implicit public method RPC,
lock-held suspension or raw state pointer is allowed. The pipeline's EventFilter
and UUIDEnricher likewise use explicit state schemas and guarded initialization;
stateless JsonDecoder and JsonEncoder need no state schema. This source update is
NOT_EXECUTED as an Atto guest; the host checks are reference tests only.

## Buffered stdout admission and explicit completion

The modern scalar select and select-plan variants call `stdio.out.write_line` directly after the pure checked enrichment computation releases its loans; the other scalar target variants compose the equivalent `demo.emit` operation. `stdio.out.write_line` admits one complete JSONL record into the bounded reactor-owned endpoint; implicit cooperative parking is allowed, but admission is not a physical delivery receipt. Preserve the resolved error ABI and propagate admission failures; do not silently drop a mandatory checked result. No guard or unsafe borrowed state may survive a potentially parking call. Orderly root exit drains admitted records under the runtime failure policy, including nonzero exits. Actual partial delivery on a failed sink is not rolled back.

Rx, functional and actor-pipe variants still explicitly await their stream/graph completion, and the task variant still explicitly awaits both query tasks. Do not infer successful physical retirement from an ordinary output call. This aligns the source target with [the owner clarification in spec #751](https://github.com/atto-lang/atto-spec/pull/751); compiler and guest evidence remains NOT_EXECUTED.

## V9: reusable select plan and entry-point cleanup

The immutable plan uses `SelectPlan.from_list([SelectCase.read(log), SelectCase.read(input)])`, with the tail at ordinal 0 and stdin at ordinal 1. These are the construction and ordinal conventions of the select-plan implementation target; a typed receive-only line-stream descriptor and a `Result<Option<string>, Error>` payload are **candidate adapters**, not established compiler APIs. No producer task or read-ahead buffer is introduced. A descriptor must retain a checked receive capability, not an escaping lexical loan. The list is fixed and constructed once after initial seeding; each `await select fair from plan` creates a distinct invocation and commits only one source. Only the winning read may consume. Losing waiters detach and must retire without cancelling the other stream. FAIR credit persists between invocations, not between independent plans. An impossible selection fails rather than busy-spinning; the result's ordinal is validated. The original cache, filtering, SQL, JSONL and EOF/failure-prefix rules remain unchanged. No dynamic mutation or heterogeneous result typing is assumed.

See [dynamic selection plans](https://github.com/atto-lang/atto-spec/blob/main/spec/06-async-and-scheduling.md#dynamic-selection-plans-target-proposed-hardening) and [Future-first compiler proposal](https://github.com/atto-lang/atto-source.rs/pull/672). No guest claim is made.

Each ordinary entry-point error boundary evaluates `trap! await run()` once (the functional variant retains its existing `get()`). Only ordinary Throw becomes Err, after lexical resource cleanup. Raise, panic, cancellation and host fatal are not relabeled as exit 1 by trap. Diagnostic admission stays outside the trap; no recursive logging. Keep existing `using` scopes for owned adapters, including asynchronous retirement. If an explicit finally-style action is needed, register `defer { ... };` in the corresponding scope immediately after successful acquisition; do not duplicate a using-owned close or assume an asynchronous close has retired. There are no finally blocks in the existing target sources. See [trap semantics](https://github.com/atto-lang/atto-spec/blob/main/language/trap-result-v1.md) and [defer semantics](https://github.com/atto-lang/atto-spec/blob/main/language/defer-recover-unwind-v1.md).

## Native select source composition

The declared package imports standard hosted `fs` and `sqlite` modules and the shared strict JSON text-object module. Source performs canonical UUID validation, exact field admission, filtering, a circular bounded 10,000-entry/16 MiB log window, snapshot copying, read-only prepared SQL and JSON escaping. Output admission is capped at 1 MiB per JSON record. Generic provider resources require explicit operator grants before `--`; guest arguments cannot grant authority. The checked select result distinguishes input EOF (`Ok(None)`), committed skip or tail update (`Ok(Some(None))`), complete output (`Ok(Some(Some(text)))`) and error (`Err`). Each arm consumes only its selected typed input outcome; no source loan survives output admission. The remaining target variants must use the same shared data rules when they are migrated. Source and host-model checks alone do not qualify any backend.
