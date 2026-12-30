# Evidence matrix

Host tests use real SQLite fixtures and bounded independent transition models. They do not establish compiled guest parity. The current nine-variant evidence is scoped to exact actual application programs.

| Backend | select | select-plan | actors | tasks | rx | functional | flow | actor pipeline | batched |
|---|---|---|---|---|---|---|---|---|---|
| Java/GraalVM (read-only) | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| LLVM native | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS |
| .NET NativeAOT | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS |
| Cranelift native | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS | LINUX_BEHAVIOR_PASS |
| Other hosted targets | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |

### Actual native selected applications (2026-12-30)

Source application bytes are pinned to `cdd85d608c3d628cc64f3d02457240f9ba078baa` (tree `5c7b546e328ef148b101e7a8fec3b22c29e7ec23`); later actor/pipeline changes preserve those two entrypoints and their imported data/hosted source bytes until the formatter-only inline conditional expansion. Real compiled select and reusable select-plan independently passed the 5-case golden and 12-case hosted probes at one and four configured carriers on Cranelift, LLVM and .NET. The hosted checks include exact file grants, symlink rejection, readonly SQLite bytes/storage-class, malformed/oversize input, pipe pressure, live complete/partial records, and idle SIGTERM physical cleanup. Separate quota replays at one/four carriers verified 16 × 60 KiB valid logs, over-1 MiB rejection without partial output, and 10,000 initial rows.

| Backend | Local golden/hosted revision | Local quota revision |
|---|---|---|
| Cranelift | `f52e757967e292f15fe1cd1764ad73b001f00252` | `0d099b49ae7091931999d107f2506026c9856b9b` with native runtime `e4bfad26acbfea8d4d1c91cf390eda398750f766` |
| LLVM | `dc80fb807afe2ff24344e5e215da0e3a93dafd47` | `6295eb7d85ea2531be5cce78d225786af7c20eb1` |
| .NET NativeAOT | `61c2148f55df363a3bf98857c3d278eab82c490e` | same |

The LLVM guest IR ASan plus runtime ASan/UBSan hosted replays also passed at four carriers. Independent Linux replays and exact-current-head regressions are ongoing. .NET Linux [52715937159](https://github.com/daedalus-fab/atto-ci/actions/runs/52715937159) encountered an async-only host policy test substring false positive before actual CLI execution. The corrected host suite passed all 141 checks at exact compiler `92edb695d877675f01a8a773352b01337d0ce3fa` (tree `5cf445481cf2ee846920263fa758f1f9483b8d80`). That exact compiler compiled and executed select, select-plan, actors and tasks from consolidated demo `e6582547ccf1f278095b7b900cb1ff2c80eaa871`: 20/20 cases for each variant on one and four carriers (160 checks), and passed the earlier Spin application regression. The full cross-platform replay [52720211447](https://github.com/daedalus-fab/atto-ci/actions/runs/52720211447) passed those four real variants, source fixtures, host suite and the earlier Spin application. Exact later .NET compiler `85cf7724904a77a1feec6b187d411057ddfc5a2a` (tree `ef63394da7714382cb20f3ebac004f5f203efc60`) passed eight real variants including batched, functional, Rx and Flow (320/320 checks at one/four carriers), all 141 host tests and the prior full Spin regression locally.

LLVM `7dad1965d6e16effde8610d71ff65b76a0468733` and Cranelift `f498c7e15d90afc5d3cdbda75f4430532983516d` with native runtime `58f8525cd968fb3e20f1f93bfe8d79405ad65b08` independently passed actual actors and tasks (80/80 per backend). The shared recursive value ABI, stateful serial actors, correlated replies and structured tasks also have separately executed generic tests. Independent Linux [52718651986](https://github.com/daedalus-fab/atto-ci/actions/runs/52718651986) passed the exact select/select-plan compiler and application steps for both native backends, with an intermittent retained-admission failure in the LLVM Spin regression. The next exact [52721380206](https://github.com/daedalus-fab/atto-ci/actions/runs/52721380206) Linux replay passed all four applications at one and four carriers via both native compilers, the native V2 runtime and sanitizer suite, and the full previous Spin wave via LLVM. Cranelift encountered the same intermittent prior Spin retained-admission failure; scheduler diagnosis remains active. Actual batched, Rx, functional and Flow independently compiled and passed 20/20 at both carrier counts via Cranelift `1cc6bec984fd3e0c2cd50e6c1c0575ca5c596e63` + native runtime `67d0d85a858601f3d6948ada05fba618bec19e95` and LLVM `a941c670841f8e55f6e91619ab6aa9ae3020cb7d`. The final exact nine-variant local native replay passed 366/366 checks per backend with explicit one and four carrier counts (eight variants × 40 checks; actor pipeline 46 including the live failure probes). LLVM compiler/runtime `5541c2eb3e804a6443cdf82b29b1382b8ce83871` tree `537650573cbf5119ce575dc9ee2646fcfd461797`; Cranelift `13da23bbc95f5d194d016a4916d04d91b1c426bc` tree `95a164afb3480ffaf906cc3b5b9ca2064430f75a` with runtime `f150691bb518d58f4a2bfd96f7bd6d970c6b0f6f` (runtime and linker bytes identical to final LLVM 5541). Source `67b6cba280663862c74251ed38908c27f282bbe5` tree `3ed0f03905b890bcb7b877e86d92cd3142378516`. LLVM nominal tests 72/72, pipeline ASan/UBSan extra 23/23; Cranelift all targets 1563 passed, 8 ignored, strict Clippy passed, final full Spin at both carriers passed locally. Final exact Linux replay [52726765139](https://github.com/daedalus-fab/atto-ci/actions/runs/52726765139) passed both entire compiler lanes, all nine actual variants and pipeline failure probes, native runtime and sanitizer tests, and the full earlier Spin application. This records all 27 active compiler–variant local executions, with Linux evidence distinguished by the table.

.NET `6ae22f1f83feb17f8ca2b4a98eb2283c210cfe04` tree `5a629a038199ae2cfa5d03e9ef0b7531ffc3f364` independently compiled all nine real source variants at demo `788c9c63d503fd93d8bfa4c183fe0af1b9315391`, passed 360/360 guest checks at one and four carriers, 141 host tests and full prior Spin both locally and in exact Linux [52722789134](https://github.com/daedalus-fab/atto-ci/actions/runs/52722789134). The new pipeline-specific open-stdin failure probe independently passed 3/3 on both carrier counts locally. At demo `d742b605fccfa408eec6c5cd7434c0d1693dcefb` the actual application source is unchanged, and the shared conformance `stdio-matrix.py` independently compiled and verified the actual .NET actor pipeline (46 checks at one/four carriers including the new probes). Earlier eight-variant Linux [52721415978](https://github.com/daedalus-fab/atto-ci/actions/runs/52721415978) passed all actual CLI checks but failed the concurrent request assertion in the earlier Spin suite; the exact newer replay passed and the transient issue remains under investigation. Source formatting was verified by the pinned corrected formatter and the subsequent actual nine-variant .NET source replay.

### Comparative CLI performance (local observation)

Three rotating, sequential trials per variant/backend/carrier configuration (36/36 correct). Every trial admitted 4,000 real JSONL inputs, verified all 3,000 exact golden outputs, used a real read-only SQLite and log, and included startup and drain. Native launchers use explicit `--carriers N`; .NET uses its carrier-count environment variable. Same macOS ARM64 host with concurrent compiler/test activity, so report local medians, not a controlled performance certification.

| Variant | Carriers | Cranelift inputs/s | LLVM inputs/s | .NET inputs/s |
|---|---:|---:|---:|---:|
| select | 1 | 10031 | 9795 | 11433 |
| select | 4 | 9997 | 10467 | 10056 |
| select-plan | 1 | 10186 | 10298 | 11750 |
| select-plan | 4 | 9790 | 10096 | 9905 |

Local native child peak RSS was at most 5.1 MiB (small preceding Git identity subprocess set the measurement floor); .NET observed 17.5–17.6 MiB. Performance source/compiled binary receipts are tracked by the shared parity harness. Selected actor/task workload, same 4,000 inputs and 3,000 ordered exact outputs across 36/36 trials:

| Variant | Carriers | Cranelift inputs/s | LLVM inputs/s | .NET inputs/s |
|---|---:|---:|---:|---:|
| actors | 1 | 8083 | 7842 | 25814 |
| actors | 4 | 7061 | 7350 | 9083 |
| tasks | 1 | 5088 | 5133 | 28018 |
| tasks | 4 | 4311 | 4120 | 7701 |

Native child RSS at most 5.1 MiB; .NET observed 18.95–19.2 MiB. The following exact .NET all-nine performance replays used compiler `6ae22f1f`, source `788c9c63`, with 54/54 trials (three rotating sequential trials for each variant/carrier, each 4,000 input/3,000 expected output). Native final exact nine-variant comparison remains pending.

| Variant | .NET 1 carrier inputs/s | .NET 4 carriers inputs/s |
|---|---:|---:|
| select | 11636 | 9483 |
| select-plan | 11877 | 9063 |
| actors | 29589 | 10466 |
| tasks | 28224 | 9028 |
| rx | 31420 | 11801 |
| functional | 31652 | 12180 |
| flow | 32210 | 15162 |
| actor pipeline | 22525 | 6732 |
| batched | 41506 | 61052 |

Peak RSS medians 17.6–20.1 MiB. These local observations include startup and drain; concurrent test activity remains a source of variation.

### Complete comparable nine-variant benchmark (final local candidates)

All 162 trials passed, three rotating trials per variant/backend/carrier, each with 4,000 input and 3,000 exact output records. Source entry bytes are identical between 788c9c63 and 67b6cba. Native compiler and runtime pins above; .NET 6ae22f1f. Tests used explicit one/four main carriers, a real read-only SQLite/log fixture, startup and drain. Same ARM64 macOS host with concurrent qualification activity; use local medians rather than isolated certification.

| Variant | Carriers | Cranelift inputs/s | LLVM inputs/s | .NET inputs/s |
|---|---:|---:|---:|---:|
| select | 1 | 9549 | 10430 | 12126 |
| select | 4 | 9631 | 9626 | 7574 |
| select-plan | 1 | 9559 | 9998 | 11440 |
| select-plan | 4 | 10014 | 10548 | 7220 |
| actors | 1 | 8113 | 7722 | 25229 |
| actors | 4 | 6760 | 7191 | 7570 |
| tasks | 1 | 5049 | 4968 | 25658 |
| tasks | 4 | 4071 | 4288 | 7721 |
| rx | 1 | 17231 | 17536 | 29658 |
| rx | 4 | 15437 | 15525 | 10568 |
| functional | 1 | 17273 | 17154 | 30638 |
| functional | 4 | 15321 | 15735 | 9444 |
| flow | 1 | 17024 | 17211 | 26704 |
| flow | 4 | 15336 | 15828 | 10853 |
| actor_pipeline | 1 | 15641 | 16250 | 20078 |
| actor_pipeline | 4 | 15069 | 15644 | 5435 |
| batched | 1 | 15307 | 15725 | 40920 |
| batched | 4 | 14877 | 14957 | 61875 |

.NET leads all nine one-carrier variants and the fastest measured configuration, batched at four carriers. LLVM leads several four-carrier stream variants. Cranelift and LLVM have much smaller observed child RSS upper bounds (about 5.1 MiB compared with roughly 18–20 MiB for .NET). Raw per-trial receipts and the benchmark harness record exact identities; Java remains read-only.

## Historical host reference models

The sections below record independent host-only/model evidence from the design iterations. Their source-free outcomes never qualify an Atto application and do not replace the current matrix above.

Require exact fixture SHA, compiler SHA, real compiled guest invocation, stdout/exit/stderr comparison, timeout, denied permissions, EOF cancellation, slow output, log rotation and malformed input. Verify actor/borrow/effect negatives and Rx demand/terminal races. A zero-step job, host-only test, or parser acceptance does not qualify.

Bounded model explores all sequences of append(A), append(B), lookup(A), lookup(B) up to length 6 at capacities 1..3; independent suffix oracle checks eviction and correlation. This is bounded exhaustive verification of the host window model, not a proof of actual runtime concurrency. Future work: model channel credits, cancellation and actor retirement with a formal transition system and verify actual compiler traces.

## Finite select/Rx lifecycle model

Run `node formal/select_rx_model.mjs`. Exhaustive reachable-state search over two input occurrences, two abstract readiness bits, a single downstream credit, one in-flight admission, fair turn, waiter registration, terminal arbitration and tail retirement. Checks credit conservation, admitted-only/exactly-once emission, atomic winner, non-suspending probe no-op, no late output, sticky terminal and physical close after tail join/ack. Abstract model only: no real scheduler, filesystem, DB cancellation or compiler proof. Fair progress requires eventual environment readiness/ack; infinite external stalls are not ruled out. Model execution receipt: {"states":94,"edges":199,"terminalStates":16,"nonSuspendingMisses":5,"suspendingParks":5}.

## Real-file and SQLite host oracle

`tests/test_host_io.py` executes seven tests against real temporary files and a read-only SQLite connection. It covers bounded framing, split UTF-8 and partial newline, cursor handoff, repeat poll, oversize and malformed byte failure, detected rotation/truncation, and read-only enforcement. Local execution: 7/7 PASS; exact Git blob `844137899f1e4305ae1a3ef1cd401a33dbe2cafb`. Host-only explicit polling reference; not an Atto host adapter, not a secure open capability implementation, not a cooperative scheduler, and cannot detect truncate-and-regrow between polls or all path races. Rotation fails closed rather than following a replacement file. The initial scan is linear and bounded; production must additionally bound startup work and total bytes.

## Output commit versus physical retirement

Finite exhaustive JS model: one credit, two input occurrences, filter/lookup/write/commit/ack, sticky terminal, and tail join. A committed output is not rolled back on cancellation before ACK. All reachable transitions checked; receipt {"states":139,"edges":180,"terminals":24,"postCommitCancel":3,"filteredTransitions":3}. Four injected faults (extra credit, early resource close, late output, rollback) rejected. This is bounded abstract verification, not filesystem atomicity, physical write cancellation, or real guest refinement. An actual partial write requires a separate typed outcome contract.

## V5–V8 target matrix extension

At the earlier design milestone, V5 functional, V6 Flow, V7 actor pipe and V8 batched had no guest execution evidence. See the current matrix above for subsequent actual qualifications. The eight-variant matrix has 72 general compiler/application cells (9 lanes), plus target-specific HDL/embedded capability checks. Host reference tests are not compiler execution. See docs/variants-v5-v8.md for differential scope.

New host tests: `tests/test_variants.py`, 7/7 local PASS, exact test blob `429d9ba70255d9ba81fe8a75e6df51d40f05b3bb`. Includes 1,456 batch/scalar SQL comparisons over all UUID sequences length 0..5 with 3 keys and 4 batch sizes, fixed DB snapshot only; actual SQLite, lazy generator and FIFO model. Batch oracle uses finite pre-ready input, not a live nonblocking stream. Flow/pipe finite graph model run: [{"capacity":1,"states":89,"edges":151,"completed":1,"cancelled":11},{"capacity":2,"states":131,"edges":236,"completed":1,"cancelled":16}]. Four mutants rejected: [{"mutation":"no_credit","reason":"credit bound"},{"mutation":"overflow","reason":"queue bound"},{"mutation":"reorder","reason":"output order or filter violation"},{"mutation":"early_join","reason":"premature join"}]. Credit in this composition model covers admission, separate bounded stage slots cover in-flight work; it is not a proof of V6 physical settlement, real scheduling, cancellation or compiler refinement.

## Batch partition refinement and variant-aware executable probe

Host-only SQLite oracle: 19,724 comparisons over all input sequences of length 0–4 from five symbols (matching, log-only, missing, filtered, malformed), all partitions with chunks of at most three, windows 1/100 and both matched-only modes. Success requires full ordered enriched-record equality; failure requires a correct prefix and the same failure outcome. A non-text SQL field rejects its entire batch; earlier batches remain committed. This is bounded fixed-snapshot evidence, not live snapshot, output atomicity, compiler or guest proof. The executable probe permits a shorter correct prefix only on expected failure for actor_pipeline/batched, retaining strict success checks and failure diagnostics. Local Python suite: 45/45. At that historical milestone all eight Atto guest variants remained NOT_EXECUTED.

## Select subscription identity model

Run `node formal/select_token_identity_model.mjs`. Exhaustive finite transition search: two channels, one subscription slot each, two monotonic generations per slot, one detached advisory ticket, readiness/close/revoke/reuse/commit. Checks that foreign and stale identities cannot commit or revoke a replacement, rejected attempts stutter, and terminal readiness can commit. Receipt {"states":1120,"edges":5716,"staleRejects":480,"foreignRejects":720,"commits":240,"terminalCommits":80,"revokes":240}. Injected faults rejected: [{"mutation":"ignore_channel","rejected":"unowned commit"},{"mutation":"ignore_generation","rejected":"unowned commit"},{"mutation":"stale_revoke","rejected":"unowned revoke"}]. This is an abstract safety model with bounded identities, not a liveness proof or C++ trace refinement. Related real native runtime regressions are in [LLVM #1223](https://github.com/atto-lang/atto-source.llvm/pull/1223); no guest qualification implied.

## Continuation identity exhaustion and physical credit model

Run `node formal/continuation_credit_model.mjs`. Exhaustive abstract safety check for capacities 1–3, three monotonic identities, two generations, pending registrations, claimed leases and external physical credits. Failure must stutter, rollover cannot reset identity or proceed with live physical credit, and close cannot erase physical credits. Retirement requires all credits returned. Results: [{"capacity":1,"states":50,"edges":174,"exhausted":8,"capacityReject":34,"blockedAdvance":14,"retire":8},{"capacity":2,"states":150,"edges":686,"exhausted":46,"capacityReject":82,"blockedAdvance":70,"retire":8},{"capacity":3,"states":270,"edges":1428,"exhausted":108,"capacityReject":106,"blockedAdvance":154,"retire":8}]. Mutants: [{"mutation":"ignore_external_credit","reason":"capacity exceeded"},{"mutation":"reset_id","reason":"ticket counter reset"},{"mutation":"advance_with_live","reason":"advance with physical credit"},{"mutation":"early_retire","reason":"physical credit remains at retirement"}]. Executed in a JS engine; not Rust runtime refinement, a scheduler liveness proof, or guest execution. Related proposed Cranelift regression tests: https://github.com/atto-lang/atto-source.cranelift/pull/1025.

## Functional CLI trap boundary

`node formal/functional_trap_model.mjs` compares a scoped operational model to a separately enumerated expected trace. 1036 cases, 9 detected mutations. Checks once-only entry, cleanup of acquired resources in reverse order, trap capture after cleanup, exact error identity, terminal bypass, nonzero exit and reporter failures outside the trap. Single operation failure plus optional independent reporter failure only; competing cleanup errors, scheduler progress, host fatal cleanup guarantees and actual compiler/runtime lowering are not proven. Every compiler lane remains NOT_EXECUTED.

## Symbolic continuation credit induction

`formal/continuation_credit_induction.smt2`: QF_LIA inductive model for arbitrary positive capacity, mathematical counters and explicit u64 identity/generation bounds. Z3 local C API evaluated exact proof blob `5e9adb594f38386aa600a6111adf3a371d420609`: 8 UNSAT obligations (including base, step, monotonicity, rollover/close and guard checks), 9 SAT feasibility checks of individual abstract transitions, 4 SAT counterexamples to weakened rules. The retirement query checks the definition, not physical reclamation. Feasibility is not a reachability/liveness result; deny is modeled as stutter, not a proof that each concrete rejection is correctly implemented. Aggregate counts intentionally abstract away individual identity ownership, memory, scheduler and actual I/O. No guest certification. CI uses Z3 CLI and checks the complete ordered result vector; package installation introduces a runner dependency.

## Competing cleanup failures

The separate `formal/cleanup_precedence_model.mjs` tests 216 combinations of body and two completed cleanup outcomes with ten mutation controls. The SMT companion verifies maximum effective priority, earliest equal-priority identity, suppression conservation, ordinary-trap bypass and retained panic CONTROL obligations. Authority: [error precedence](https://github.com/atto-lang/atto-spec/blob/main/spec/07-errors-and-failure.md#cleanup-and-effect-precedence) and [checked error regions](https://github.com/atto-lang/atto-spec/blob/main/language/checked-error-regions-v1.md). Models start after callback-specific effect normalization and assume cleanup boundaries completed; no guarantee of host-fatal cleanup, actual supervisor delivery, arbitrary nested scopes, or compiler lowering. Host/model only; all guests remain NOT_EXECUTED. Solver gate requires five UNSAT and four SAT in order.

## Staged reply commit boundary

Run `node formal/staged_reply_model.mjs`. Independent finite abstract model: two incarnations, one pending request per incarnation, staging, successful or failed turn return, cancellation and restart. Staging itself is not observable settlement; successful return commits only a staged reply; missing staged reply fails; a failed/cancelled turn cannot publish success; settled history cannot be rewritten or duplicated. Stale incarnation attempts stutter. Results: {"states":72,"edges":648,"commits":9,"stale":288,"failedAfterStage":9,"revokedAfterStage":9}. Mutants: [{"m":"stale","reason":"stale authority changed state"},{"m":"early_publish","reason":"staging published reply"},{"m":"publish_on_failure","reason":"failed turn published reply"},{"m":"duplicate","reason":"terminal replay"}]. The model deliberately omits values, typed mailbox lowering, resource accounting and scheduler/liveness guarantees. Java reply registry execution is separate and does not establish staged turn semantics.

## Multi-request reply correlation and admission

The exact merged `service_reply_model.mjs` blob
`9b5d08ffc695751fe367bd45431d7c1df518a8d7` was executed locally with Node
22.16.0: 420,175 transitions, three detected mutant controls.
The new `service_reply_correlation.mjs` adds two concurrent logical requests,
two response types, three ticket IDs per generation, two generations and a
six-action exploration horizon. Local Node 22.16.0 executed exact blob
`5e00391705e31f0808269be6ebec9e677dd2cd0d`: 3,152 states, 25,272 edges,
21,611 stuttering edges and 2,574 settlement-producing edges. Six deliberately
incorrect variants (capacity, stale generation, wrong ID, wrong type,
duplicate settlement and lost restart cancellation) were detected. This is
bounded logical-ledger evidence, not proof of authenticated mail, physical
retirement, actual actor scheduling, cancellation progress or guest lowering.
No source-organization CI or private mirror execution is claimed.

The model's reply action denotes final logical commitment, **not** the call
to `respond_with` that stages a response inside a running turn. The merged
`staged_reply_model.mjs` independently checks the stage/commit boundary;
no failure after staging may be reported as successful. The correlation
model's capacity is logical pending requests, not physical I/O credits.

## Grouped log snapshot linearization

`node formal/grouped_snapshot_model.mjs` exhaustively compares a fixed-capacity ring snapshot with an independent history-suffix oracle for three keys, capacities 1–3, up to four initial records and up to two appends interleaved between per-key result collection and delivery. Two requested keys may coincide. Stable occurrence IDs distinguish duplicate log entries and require FIFO order. Negative controls deliberately split the snapshot, read a live ring after admission, deduplicate occurrences or reverse them. This is a bounded host model of the contract of `matches_grouped`: it does not prove that an actual actor acquires one guard, copies values safely, or prevents another writer from entering the protected region. Real guest and scheduler qualification remain NOT_EXECUTED.

## Symbolic ring-window append induction

The grouped snapshot model's finite history coverage is complemented by `formal/grouped_ring_induction.smt2`. It proves, for arbitrary positive mathematical capacity and arbitrary admissible count, cursor, and contents, preservation of the ring representation under one append. The per-occurrence induction hypothesis is instantiated at the old element needed for a retained index. Six counterexample obligations cover cursor/size closure, valid indices, retained-slot identity, new-slot identity, equality with the logical history suffix, and injectivity. Four satisfiable defective-rule controls cover stale cursor, missing saturation, omitted eviction and reading the pre-append ring. The empty-window base case is vacuous (no represented occurrences). This mathematical model is not proof of machine integer overflow bounds, actual allocation, actor locking, snapshot copying, or compiler lowering. Guest evidence remains NOT_EXECUTED.

## Byte framing refinement and real-file boundaries

`formal/tail_framing_induction.smt2` checks one logical byte transition at arbitrary positive mathematical line limit, assuming an append-only file prefix, with an arbitrary retained-index induction hypothesis. Six counterexample queries check cursor/length representation, one-byte consumption, pending byte identity, delimiter settlement, exact-limit rejection and no partial publication; five SAT controls expose deliberately defective cursor, limit, publication and placement rules. On rejection the abstract cursor stops; the real host reader may have read ahead within a chunk and closes on failure. UTF-8 validity, file identity and physical reads are separate. Two executable real-file tests compare all initial byte cuts, subsequent single-byte appends and repeated polls against a whole-prefix split oracle; include split multibyte scalars, duplicates, empty records, exact-limit delimiter and malformed suffix. HOST_ONLY, not Atto guest or filesystem-race certification.

## V9 select-plan and trap migration

The ninth variant, `src/select-plan.atto`, originally had only source and model evidence. See the current actual-execution matrix above. Source guards check once-only plan construction, explicit FAIR await, stable ordinal dispatch, no polling, and uniform ordinary-Throw entry boundaries across all nine variants. The existing functional trap and select lifecycle host models remain reference-only; they do not execute these sources or prove the line-stream select adapter, cleanup lowering, fairness, or physical waiter retirement. The guest probe accepts `--variant select-plan` with the same strict prefix contract as ordinary select.

### V9 reusable-plan bounded model

Run `node formal/select_plan_demo_model.mjs`. Two finite streams each contain two items followed by EOF; explore explicit invocation, readiness masks, cancellation, FAIR rotation, one-item owned cache snapshot, and abstract cleanup order. Independent transition assertions reject five mutants. Executed model receipt: `{"states":77,"edges":462,"terminals":39,"mutants":{"reset-fair":"loser consumed or FAIR violated","consume-loser":"loser consumed or FAIR violated","tail-eof-ok":"wrong EOF classification","close-order":"cleanup order","bad-snapshot":"input snapshot or ordering"}}`. This is a finite source-free model, not a refinement proof of Atto source, physical waiter retirement, real I/O, scheduler liveness, error cleanup precedence or compiler execution.

Symbolic arbitration proof: `formal/select_plan_arbitration.smt2`, exact blob `05120a903b1e61a0c9924d247bd498eceaac9187`, executed with the local Z3 library. Seven UNSAT safety obligations, five SAT feasibility witnesses and three SAT weakened-policy counterexamples. Covers mathematical counters, two ready bits, atomic choice, cursor rotation, cancellation and arbitrary positive ring capacity. The model abstracts physical retirement and assumes the arbitration transition; not a compiler, runtime, or liveness proof. The cleanup proof workflow checks the exact expected solver transcript.

### Pipeline failure while input is open

Run `python3 -B tests/guest_pipeline_failure_probe.py -- <compiled pipeline launcher>` using the same explicit carrier configuration as the other hosted checks. This executes three end-to-end failure cases while stdin remains deliberately open: malformed input at the decoder, an over-quota result at the downstream encoder, and a malformed live-tail record after one exact committed output. Each case must retire the idle graph, report a diagnosed positive failure, emit no additional or partial record, and preserve the read-only SQLite bytes.
