# Atto stdio CLI demo

Nine alternative Atto implementations of a Unix JSONL enrichment CLI. The select and select-plan variants are being qualified as native applications with the declared package and checked shared source. All nine variants now use the modern declared package and shared source-level data contracts. The actor and task variants are undergoing mailbox/task qualification; the reactive, lazy, Flow, actor-pipe and batched variants are modern target-source candidates pending execution. See the verification matrix for executed evidence.

| Variant | Source | Strategy |
|---|---|---|
| select | [select.atto](src/select.atto) | Single owner, multiplex stdin and log readiness |
| select plan | [select-plan.atto](src/select-plan.atto) | Reusable immutable FAIR selection plan, explicit await |
| actors | [actors.atto](src/actors.atto) | Independent log and SQLite actors, sequential lookup |
| tasks | [tasks.atto](src/tasks.atto) | Actor-owned resources, two concurrent lookup tasks |
| rx | [rx.atto](src/rx.atto) | Demand-driven observable pipeline, ordered async mapping |
| functional | [functional.atto](src/functional.atto) | Lazy functional pull pipeline |
| flow | [flow.atto](src/flow.atto) | Explicit one-credit subscription |
| actor pipeline | [actor_pipeline.atto](src/actor_pipeline.atto) | Typed serial actor pipe graph |
| batched | [batched.atto](src/batched.atto) | Dense columns and bounded SQLite microbatches |

Shared typed validation, bounded log window and JSON encoding: [common.atto](src/common.atto). Generic hosted source composition for the first two variants: [hosted.atto](src/hosted.atto). The actor-based variants use [services.atto](src/services.atto) for sealed serial cache/SQLite actors, correlated typed requests and an independently scheduled tail follower. [pipeline_support.atto](src/pipeline_support.atto) supplies typed source-stage transformations. Each pipeline root owns its services and follower, and joins or cancels its pipeline task within the enclosing lexical task scope; [batch_data.atto](src/batch_data.atto) implements dense columns, grouped source snapshots and one generic prepared SQL IN query. The [contract](docs/contract.md) records lifecycle and candidate APIs for all variants. Compiler-owned `atto.std/json_text_object` supplies strict text-object decoding from `atto-common-source`. The Atto application supplies the lookup SQL, window semantics, event filtering and output JSON; the native providers supply generic checked I/O.

Intended usage (after compilation and host capability admission):

```sh
cat events.jsonl | enrich --allow-read "$PWD/users.sqlite" --allow-read "$PWD/application.log" -- \
  --db "$PWD/users.sqlite" --tail "$PWD/application.log" --window 100 --level error
```

Optional `--matched-only` suppresses events with no matches. stdout is exclusively JSONL; diagnostics go to stderr. Both SQLite and log matches are retained. Only the last N complete valid log entries are retained (default 100), including duplicates; UUIDs are canonicalized to lowercase. Seed before accepting stdin.

Both select variants have single-owner semantics. The static variant explicitly awaits a fair typed `select`, and the plan variant builds descriptors once after seeding, with each `await select fair from plan` admitting a fresh selection. Checked line results distinguish EOF, skipped events, emitted JSON and failures. Resource retirement is checked on every application exit; the runtime retains responsibility for cancellation and forced retirement. Other variants retain their target `trap!`/scoped resource design until qualification.

## Borrowing from two owners

[Merging log cursors](verification/log_cursor.atto) reads the earlier of two pending log
entries and breaks timestamp ties in favor of the left cursor. Both cursors remain owned by
the caller. The shared `lt=entry` limits the returned view to the time both inputs are valid.
Only the selected sequence number is copied out. The guest exits with `12`, the difference
between the two selected sequence numbers.

Run this standalone example with a compiler that supports the
[named lifetime syntax](https://github.com/atto-lang/atto-spec/blob/6c0d0d0c635c2bd10efd3206b806289c95d13928/spec/27-inferred-lifetimes.md).
The `lt!` binder is part of the signature. Ordinary calls infer their loans.

## Run the executable host contract tests

```sh
python3 -m unittest discover -s tests -v
```

Python is **test-only**, not an Atto CLI implementation. The suite uses actual SQLite and a bounded transition model; it does not compile Atto or prove scheduler behavior. See [verification matrix](docs/verification.md). No compiler lane is marked PASS without actual guest execution.

Run the finite select/Rx lifecycle model with `node formal/select_rx_model.mjs`. It checks explicit wait vs immediate-probe behavior, credit conservation, terminal arbitration and retirement; host model only.

See [V5–V8 contracts](docs/variants-v5-v8.md) for the new adapter boundaries and ordering guarantees.

## Behavioral probe for a real executable

On POSIX, run `python3 tests/guest_probe.py -- /absolute/path/to/enrich` with a trusted, already-built executable (or trusted launcher plus arguments). This is a test utility, not the application CLI. It creates a temporary SQLite database and log, checks golden JSONL, matched-only, empty EOF, malformed first record, and malformed input following a valid first record. It bounds stdout/stderr independently and enforces a deadline. It reports `BEHAVIOR_MATCH_ONLY`, not compiler provenance or full parity. It is not a sandbox; use only trusted binaries. The probe uses a real stdin pipe with concurrent bounded stdout/stderr draining; host negative controls include full-duplex pipe pressure, EOF and premature successful exit. Static log fixtures and synthetic child processes do not establish guest-level backpressure, live tail races, permission admission or cancellation correctness.

Use `--grant-fixtures` before `--` for native Atto launchers requiring exact file read grants; the probe authorizes only its generated SQLite database and log. Use `--variant actor_pipeline` or `--variant batched` before `--` for the two variants with a permitted shorter committed prefix on failure. Success still requires the entire exact ordered result. The bounded batch refinement oracle tests fixed snapshots only; it is not a live scheduling proof.

For the hosted file, SQLite, readiness and cancellation checks, run `python3 tests/guest_hosted_probe.py -- /absolute/path/to/enrich`. The probe explicitly grants only its fixture DB and log, then checks denied grants, symlink escape rejection, strict input, readonly SQLite, pipe pressure, partial live-tail records and SIGTERM while stdin remains open. Run this against each single-owner native variant with one and four configured carriers.

Service and pipeline actors select the runtime-owned `workers` supervisor explicitly. The pipeline uses two service actors and four serial stages. Each stage narrows its mailbox capacity to one. The strict test configuration sets `ATTO_REQUIRE_EXPLICIT_SUPERVISOR=1` and `ATTO_WORKERS_MAX_CHILDREN=6`. At one slot the second service must fail with a quota diagnostic. At five slots the fourth stage fails inside the guest trap, so the process must return 2 with the application’s pipeline error. Both failures must leave stdout empty and the database unchanged. This bounded profile exercises admission and does not certify the full hierarchy or restart policy.

The [native stdio CI workflow](.github/workflows/native-stdio.yml) checks out the exact compiler and runtime Git trees for LLVM, Cranelift and .NET, compiles all nine actual source variants to native executables, and runs the golden, hosted, quota and pipeline failure probes on one and four root carriers. The workflow records each native build receipt and requires all 366 behavioral checks per backend to pass. Existing host-model CI remains independently available.
