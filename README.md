# Atto stdio CLI demo

Nine alternative **Atto target-source** implementations of a Unix JSONL enrichment CLI. They are design fixtures, not binaries or claims of current compiler support.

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

Shared types and correlation logic: [common.atto](src/common.atto). API assumptions and precise lifecycle: [contract](docs/contract.md). The module paths, SQLite/tail/Rx/actor adapter interfaces and some syntax are candidate integration surfaces. Do not package these as runnable Atto commands until real compiler/runtime evidence exists.

Intended usage (after compilation and host capability admission):

```sh
cat events.jsonl | enrich --db users.sqlite --tail application.log --window 100 --level error
```

Optional `--matched-only` suppresses events with no matches. stdout is exclusively JSONL; diagnostics go to stderr. Both SQLite and log matches are retained. Only the last N complete valid log entries are retained (default 100), including duplicates; UUIDs are canonicalized to lowercase. Seed before accepting stdin.

The `select` and `select plan` variants have the same single-owner semantics. The plan is built once after seeding, then each `await select fair from plan` admits one fresh selection. Entry points use `trap!` to handle ordinary throws; scoped `using` handles owned resources. Any explicit cleanup should use `defer { ... };` in the owning scope instead of `finally`.

## Run the executable host contract tests

```sh
python3 -m unittest discover -s tests -v
```

Python is **test-only**, not an Atto CLI implementation. The suite uses actual SQLite and a bounded transition model; it does not compile Atto or prove scheduler behavior. See [verification matrix](docs/verification.md). No compiler lane is marked PASS without actual guest execution.

Run the finite select/Rx lifecycle model with `node formal/select_rx_model.mjs`. It checks explicit wait vs immediate-probe behavior, credit conservation, terminal arbitration and retirement; host model only.

See [V5–V8 contracts](docs/variants-v5-v8.md) for the new adapter boundaries and ordering guarantees.

## Behavioral probe for a real executable

On POSIX, run `python3 tests/guest_probe.py -- /absolute/path/to/enrich` with a trusted, already-built executable (or trusted launcher plus arguments). This is a test utility, not the application CLI. It creates a temporary SQLite database and log, checks golden JSONL, matched-only, empty EOF, malformed first record, and malformed input following a valid first record. It bounds stdout/stderr independently and enforces a deadline. It reports `BEHAVIOR_MATCH_ONLY`, not compiler provenance or full parity. It is not a sandbox; use only trusted binaries. The probe uses a real stdin pipe with concurrent bounded stdout/stderr draining; host negative controls include full-duplex pipe pressure, EOF and premature successful exit. Static log fixtures and synthetic child processes do not establish guest-level backpressure, live tail races, permission admission or cancellation correctness.

Use `--variant actor_pipeline` or `--variant batched` before `--` for the two variants with a permitted shorter committed prefix on failure. Success still requires the entire exact ordered result. The bounded batch refinement oracle tests fixed snapshots only; it is not a live scheduling proof.
