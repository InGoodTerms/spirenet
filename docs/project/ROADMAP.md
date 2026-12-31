# Roadmap and gates
Milestones are guidance, not evidence that a curriculum is optimal. Use actual paired evaluations and retention of earlier skill to decide when to advance.

**Post-audit priority (2026-12-30):** finish the current ordinary PPO session unchanged. Verify and preserve the checkpoint; before changing the curriculum, implement and test resume safety (SAFE-001), actual ascension sampling (TRAIN-004), host/checkpoint compatibility (INFRA-004), and real-host evaluation safeguards (VAL-003). Match hidden-information testing to the actual production flags (VAL-002) before promoting the harder-ascension policy. Independent live-game parity and missing audit evidence remain open (VAL-001/004). See [audit plan](updates/2026-12-30-source-audit-plan.md).

| Gate | Action |
|---|---|
| <25% A0 | Ordinary A0 PPO |
| >=25% A0 | After safety and validation gates above, pilot A1/A2 (suggested 80% A0 / 20% A1–2) |
| >=50% A0 | Pilot A3/A4 (suggested 40% / 30% / 30% across A0 / A1–2 / A3–4) |
| >=70% A0 | Pilot A5–A7 (20% / 15% / 25% / 40% across prior groups plus A5–7) |
| >=90% A0 | Prioritize A8–A10; adapt mix to measured high-ascension results |
| Independently confirmed >=50% A10 | Begin staged AgentOWL-inspired and milestone credit-assignment research |
| 70–80% A10 | Diagnose plateaus and test best learning-efficiency methods; basic engineering/throughput improvements start earlier |
| >=90% A10 | Fresh independent verification; plan character transfer |

For each curriculum change, preserve a baseline, introduce difficulty gradually, measure both new and old difficulties and review regression. No need to wait indefinitely for exact thresholds if data supports an agreed revision; record it in DECISIONS.md.

## Current checkpoint and next gates — 2026-12-31 Eastern

- **A0 25% milestone reached** on the reused 2,048-game development panel: v16074 24.46%, v19813 30.57%, v22273 34.72%. v22273 vs v19813 paired +4.15 pp (p=0.000296659). A1/A2 baseline gains are numerically positive but inconclusive; no claim that mixed training is superior to equal-compute A0-only training.
- **Sampling verified in isolated research:** 6 local sampler tests, a 10-minute pilot and 3.5-hour experiment; recorded episode mix 80.05%/9.99%/9.97% (includes orderly shutdowns). User explicitly allowed this one research-only experiment with unresolved observation audit; this is not general permission to skip promotion gates. Keep all three checkpoints and optimizer state. No production merge/deployment.
- **Next near-term:** complete remaining safety, provenance, actual production-flag observation and independent parity verification, classify new ambiguous game mechanics with Tyler, then decide on v22273 promotion. Establish a guarded mixed-profile dispatcher and accurate local-run dashboard/status. Use the 80/10/10 curriculum while advancing toward 50% A0 only after approval of the next session. No new ascension tier until its agreed gate or a documented owner-approved change.
- **Long-term product:** preserve independent fork and own weights; credible Ironclad A10 then character transfer; statistics and public-information weighted suggestions for a future run helper, with no automatic play requirement. Card analytics evaluation-only; no claims of causal card value from deck composition alone.

## Phases
- [x] Fork, port, headless boot, ROCm compatibility.
- [x] Initial observation, driver, determinism and internal replay validation.
- [x] Establish training/evaluation routine and normal-vs-boss experiment.
- [x] Independent static source/performance audit completed; issues documented (not fixed).
- [ ] Protect resume/checkpoint compatibility, verify evaluation backend and actual curriculum sampling.
- [ ] Complete fuller independent live-game fidelity and production-flag hidden-state audit (before relying on higher-difficulty conclusions).
- [ ] Benchmark batching between sessions (PERF-001); separately test learner precision (PERF-002); cache dashboard data (DASH-002).
- [ ] Ironclad curriculum and A10 progression.
- [ ] Controlled research at 50% A10.
- [ ] Final high-confidence A10 benchmark on fresh seeds.
- [ ] Transfer to Silent, Regent, Necrobinder, Defect and Fool; evaluate individually.
- [ ] Contextual statistics website and post-run review companion.

Research and application work are separate from mainline training. See RESEARCH.md and tickets/INDEX.md.

## Parallel research workflow
Prepare benchmarking and agent coordination infrastructure
during ordinary training. At independently validated 50%
Ironclad A10, begin staged AgentOWL and milestone-credit
experiments. Use external CPU tests to screen candidates
before spending local GPU time. Only promote improvements
after controlled full-game evaluation.
