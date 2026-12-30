# SpireNet fork — independent source audit
Date: 2026-12-30 (US Eastern). Reviewed archive commit: 6814d7151b79cdfcd0a4cec8427602ce4f61c80e.

## Scope and disposition
Read-only audit of tracked fork, previously supplied active-run configuration and metrics, and Dashboard Pro 2.3. Current local working tree, ignored game assemblies/catalog, current checkpoint and ROCm execution are not available. The source archive is not the live checkout; do not overwrite it. Three specialist reviews cover learning/evaluation, host fidelity and throughput. The archive contains 247 Python files; all parsed by Python AST. No full runtime suites or GPU benchmark were completed. No evidence found requiring a model reset, but independent live-game fidelity is not established. Continue ordinary PPO for the current session.

## Proposed tickets (IDs provisional; reconcile with local tickets before adoption)
| ID | Priority | Goal |
|---|---|---|
| SAFE-001 | High | Fail closed on missing/invalid resume checkpoint and protect existing run directories. |
| TRAIN-004 | High | Verify actual ascension distribution before introducing A1/A2. |
| VAL-002 | High | Audit hidden-input independence using exact production reset flags and tokenizer. |
| INFRA-002 | High | Validate checkpoint, host, vocab and catalog compatibility; migration manifests. |
| VAL-003 | Medium | Require explicit real vs fake eval backend, verify complete runs, strengthen panel identities and provenance. |
| PERF-001 | High | Controlled actor batching benchmark; evaluate overlap only after measuring. |
| PERF-002 | Medium | Benchmark learner precision separately, with numerical and behavior checks. |
| DASH-002 | Medium | Incrementally process active log; cache completed runs and evals. |
| VAL-004 | High | Complete site-table and real-game parity tests; repair version-pinned search tests. |

## Detailed evidence and acceptance

### SAFE-001 — resume and overwrite safety
- `py/spire/train.py:1492–1495,1526–1549`: bare --resume does not reject missing latest.pt; load is conditional on file existence. Explicit --resume-from is checked. Fresh initialization may follow missing implicit checkpoint.
- `train.py:2347–2385`: supervisor mutates directory metadata before learner validation, removes weight publications, and unlinks historical metrics when not resuming. New run should refuse to overwrite an existing run unless explicitly authorized; use an exclusive run lock.
- Acceptance: missing, incompatible, invalid checkpoints fail before filesystem mutation. Existing metrics and checkpoint hashes unchanged in failure tests. Preserve explicit resume-from into new experiment run. No trainer modifications during live run.

### TRAIN-004 — curriculum verification
- `train.py:2683–2691`: generated sampling file writes global ascensions but omits lineup_ascensions.
- `actor.py:337–351,387–389`: missing per-lineup field retains base override, and per-lineup takes precedence over global.
- Uploaded active run config has both global A0=100% and IRONCLAD override A0=100%. A global-only update can leave training A0-only.
- Acceptance: inspect resolved sampling.active.json and actual episode counts; test 10,000 draws against intended distribution. Make override semantics visible; modify both fields or remove override explicitly. Maintain A0 retention. No curriculum change until measured gate.

### VAL-002 — match hidden-information tests to production
- `host/SpireHost.Obs/Tests/LeakTests.cs:1403–1406,1550`: leak test reads only StructuredRefs reset bit; explicitly constructed encoder does not set Forecast or Calc. `Encoding/EncoderOptions.cs:13–17` defaults these false.
- Uploaded config has flags 795 with Forecast and Calc enabled. Existing passing baseline audit does not verify those extension tables. No confirmed hidden leak.
- Acceptance: run hidden-state perturbation checks with exact flags for production, compare emitted public observation and tokenized samples/legal actions. Record meaningful coverage. Ensure leak test honors requested bits or rejects unsupported options.

### INFRA-002 — compatibility and future game updates
- `py/spire/evalpanel.py:306–311`: validates vocab hash, but validates catalog hash only on explicit override. Default mutable path can change.
- `evalpanel.py:626–627`: evaluation host creation omits expected_hashes; `host.py:434–435` validates header only when expected hashes supplied.
- `train.py:1526–1549`: resume path verifies particular tokenizer features then rewrites checkpoint metadata, but no explicit saved vocab/catalog hash match in this path.
- Acceptance: mismatched catalog, vocab or actual host abort before use even with same tensor shapes; explicit tested migration path for legitimate changes. Capture game DLL hash, release, catalog/vocab hash, flags, git revision, resolved config, dependency versions, starting checkpoint hash, evaluation panel hash and result metadata. Keep game assets out of Git.

### VAL-003 — evaluation validity
- `evalpanel.py:624–647`: omitting host command selects FakeHost, returns normal output; previous user eval explicitly selected real host. Require explicit backend selection, validate identity.
- `evalpanel.py:123–131` freezes seeds but not all distribution metadata; :262–263 paired comparison overwrites duplicated keys. Validate unique canonical seeds and comparisons by seed/lineup/ascension.
- Periodic eval reset flags should be explicitly matched to checkpoint (CLI :611–620 does; periodic path :499–506 omits explicit flags).
- SPRT :590–593 processes completion-order episodes (:388–390); shorter losses may finish first. Use prespecified seed order or fixed complete cohorts instead.
- Acceptance: incompatible/duplicate/partial inputs rejected from final milestone claims, real backend labeled and hash checked, frozen holdout panel, report independent and paired comparisons; use independent training repetitions for claims about training methods.

### PERF-001 — actor batching / overlap
- Uploaded latest sample near v16610: median ~676 decisions/s across recorded intervals, reported inference group size around 4.5 with cap 32; inference stage ~87% of measured actor Python stage time (includes sync and CPU overhead, not pure GPU kernel use).
- `actor.py:829–840` eager forward already autocasts BF16 and immediately copies output to CPU using .cpu().numpy(). :869–880 no event in eager path, so no true GPU overlap from max_inflight=2 with graphs disabled. :1649–1651 launch waits for batch fullness/time/no busy hosts; :2006–2014 groups by token bucket, records inference stage.
- Current config max_wait_ms=.3, min_group=1, max_batch=32. Test wait .3/.6/1.0 ms and group 1/2/4 separately, keep 32 envs, same checkpoint and seeds; run exploratory 5–10 minute trials after warmup, repeat best vs control. The existing bench_real_host.py is Windows-oriented, uses pipe transport and an untrained policy (lines 65–74, 193–206, 371–375), so use short training A/B on Linux instead. Verify optional native tokenizer acceleration is loaded (tokenize.py:152–155,1277–1278,1493–1495,2206–2208). Record samples/hour, decisions/s, group size, CPU/GPU time, lag, errors, win rates, power and thermal peak.
- Acceptance: repeatable >=5% wall-clock sample throughput improvement, no fidelity or material policy quality regression, no extra thermal/memory pressure outside limits. Do not blindly increase environments. Only then investigate safe graph/async readback with lifetime and numerical tests; do not just remove required synchronization.

### PERF-002 — learner precision
- `learner.py:884` learner autocast uses cfg.bf16; current config false. Actor BF16 is independent.
- Try learner BF16 separately with same checkpoint, optimizer and seed; check finite gradients/loss, masks, logprob/KL, value/return behavior and evaluation. Do not enable graph or compile concurrently. Benchmark before promoting.

### DASH-002 — dashboard overhead
- Dashboard Pro v2.3 source (separately supplied): periodic render reparses complete lineage and evaluation files. Large logs already exceed 100MB.
- Cache completed segments, incrementally tail active file with incomplete-line/truncate/rotation handling, preserve exact counters and chart extrema. Add generation latency/staleness indicators and benchmark with watcher enabled/disabled.
- Acceptance: same totals/curves, resume/rotation fixtures pass, no more than 2% measurable training throughput loss. Card statistics remain eval-only opt-in, no causal ranking claims; death-per-floor should differentiate count from conditional risk given reached floor.

### VAL-004 — version-pinned and actual-game parity tests
- `host/SpireHost.Search/Tests/DeckForkTests.cs:37–38,68,108–111` contains v0.114 hash expectations, guaranteed mismatch under the v0.115 hashes. Repair expectations only after checking new semantics; run test; normal PPO does not invoke this experimental search test.
- `host/SpireHost.Fidelity/SiteTable.cs:141–161` depends on missing audit fixture notes. Obtain or regenerate local IL site evidence, do not simply skip.
- Independent real-game seed/state transitions still not verified. Compare user-recorded actual-game traces against host with same version/profile/seed/actions: initial state, map and offers where possible, combat legal choices, damage, block, RNG and transitions. Internal replay/determinism is necessary but insufficient.
- Add migration checklist and update stale README/host release documentation without changing historical upstream results.

## Order of execution
1. Preserve current checkpoint; finish current run normally.
2. SAFE-001, TRAIN-004, INFRA-002 and real-vs-fake gate before next curriculum or version migration.
3. Complete hidden-info validation plus site-table and real-game parity; do not claim independent parity until confirmed.
4. Run short controlled performance tests between training sessions and promote only measured wins.
5. Dashboard incremental cache separately; hold card analytics to previous rule.
6. Preserve agreed A10 research milestone (independent 50%) for bigger algorithm studies. Reward shaping may influence long-term strategy: record components and ablate only with evidence of plateau; no arbitrary objective changes now.
