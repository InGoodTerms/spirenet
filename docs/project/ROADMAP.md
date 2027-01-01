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

## Remote project operations — owner request 2026-12-30
- [x] Scoped remote connection, isolated CPU tests, docs deployment and protected-profile GPU start.
- [ ] Verify clean 600 s duration, remote graceful stop, and complete 256-episode real-host evaluation (INFRA-005); then launch one authorized 8 h ordinary A0 PPO continuation. Measure terminal outcome and evaluate before curriculum decisions.
- [ ] Verify automatic user service startup after reboot, including pre-login lingering, credentials and network availability; no reboot during training. Fail closed after interrupted job; no automatic model restart.
- [x] Add daily independent Training Validation Agent with weekly RL research screening. Existing release watch, dashboard research and project audit continue. Manager alone dispatches authorized jobs; agents recommend and report, not mutate the live trainer.
- [ ] After remote pilots, complete safety/provenance and validation gates before new ascensions. No change to existing milestone schedule or 50% A10 research gate.
