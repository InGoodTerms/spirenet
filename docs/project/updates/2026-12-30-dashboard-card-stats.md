# Project roadmap update — 2026-12-30 (US Eastern)

This dated addendum updates priorities in ROADMAP.md and the ticket index.
It preserves existing training milestones and decisions. Live local metrics,
git state and checkpoint identity remain authoritative. The last verified
expanded A0 evaluation is v16074, 501/2048 (24.46%); current training has
continued from that checkpoint but has not yet been independently evaluated
in the supplied conversation.

## Current phase and next session

1. Continue the normal Ironclad A0 PPO session begun around 10 AM Eastern.
   Do not interrupt it to add analytics. Preserve the normal PPO branch;
   boss-assisted practice is shelved (EXP-001), not deleted.
2. At session end, confirm final stop/checkpoint, save a named backup and
   evaluate the unmodified EMA checkpoint on the existing 2,048-seed panel.
   Record wins, mean floor, failures, time and samples; check GPU/host health.
3. If the result convincingly meets 25% A0, preserve the pure-A0 baseline
   and pilot A1/A2 using the existing 80/20 guidance. If the result is
   marginal, confirm with additional independent seeds before promotion.
   Otherwise continue ordinary A0 training.
4. Before relying on higher-difficulty claims, expand fidelity/hidden-state
   validation (VAL-001). Do not confuse internal determinism or replay
   selfchecks with independent live-game parity.
5. Separate, optional STATS-001 work can start around the next planned
   evaluation after the current session. First inspect eval-only source,
   verify complete public deck observations and test on a small cohort.
   Baseline training/evaluation remains unaffected and takes precedence.

## Milestone schedule (performance gates, not guaranteed dates)

| Gate | Main training | Parallel work |
|---|---|---|
| Current, near 25% A0 | Normal A0 PPO, end-of-session evaluation | Dashboard v2.1 local acceptance; plan eval-only card analysis |
| Confirmed >=25% A0 | Pilot A1/A2: 80% A0, 20% A1-A2 | Optional card-statistics benchmark, when training is paused; expand fidelity audit |
| >=50% A0 | Pilot A3/A4: 40% A0, 30% A1-A2, 30% A3-A4 | First card analytics if gate passed; review earlier ascension retention |
| >=70% A0 | Pilot A5-A7: 20% A0, 15% A1-A2, 25% A3-A4, 40% A5-A7 | Track curriculum and any simulator regressions |
| >=90% A0 | Prioritize A8-A10; adjust using measured performance | Independent fidelity and hidden-state audit; fresh A0 confirmation |
| Independently confirmed >=50% A10 | Preserve baseline; begin separately controlled AgentOWL and milestone credit research | RES-001, RES-002; benchmark equal wall time and samples |
| 70-80% A10 | Diagnose plateau and test most promising efficiency ideas | RES-003; evaluate across distinct training repeats |
| >=90% A10 | Fresh blind verification; plan character transfer | Publish only validated results; transfer to remaining characters individually |
| All characters validated | Continue maintenance and transfer as needed | Contextual card-statistics website and post-loss coaching addon |

At every difficulty change, evaluate previously trained ascensions too; preserve
a checkpoint and rollback option. Advance only on measured performance, not
wall-clock promises. A0 goals do not imply an A10 win rate. The existing
2,048-seed development validation has been reused, so final claims require
sealed independent panels.

## Card-statistics workstream — STATS-001 (Research documented; implementation queued)

- Current logs do not identify cards in individual episodes. Do not estimate
  historical card win rates from aggregate decision/verb counts.
- Start with complete public deck IDs from the evaluator's existing frames;
  if terminal deck is incomplete, use verified last observed deck and label
  explicitly. Record each card once per completed episode and join by
  checkpoint, panel, seed, game/vocab, character and ascension.
- Run the ordinary checkpoint evaluation with the current evaluator first;
  prototype an opt-in evaluator-only capture, no modifications to training
  actor/learner hot path. Aggregate a small JSON sidecar after evaluation.
  Dashboard reads this sidecar, not raw frames. Never schedule extra games
  automatically just to refresh the panel.
- Display per-card appearances, wins, associated win rate and uncertainty;
  minimum 50 completed episodes for rankings, prefer 100+ for highlights.
  Separate cohorts and clearly label association (selection bias), not
  causal card power. Later, only if reliable and cheap, capture eligible
  offers and chosen cards to calculate pick rate / pick-conditioned win rate.
- Use only authorized local artwork if available, with text fallback; no
  proprietary assets bundled into Git.
- Acceptance: same fixed checkpoint, seed panel, env count, greedy EMA
  settings, verified outcomes and public terminal observations. Alternate
  baseline vs instrumented evaluations in at least 3 paired repetitions.
  Median evaluation wall-time regression <=2% as a measurement tolerance,
  no measurable live training throughput regression; report timings,
  memory and bytes. If noisy, repeat or leave off. If slowdown persists,
  keep offline-only or scrap. No additional GPU usage in dashboard.
- Source details and exact acceptance tests: tickets/backlog/STATS-001.md.
  Do not delay the main training curriculum waiting for analytics.

## Roadmap / ticket status deltas

| Ticket | State | Next action |
|---|---|---|
| TRAIN-001 | Active | Finish current A0 continuation and evaluate |
| TRAIN-002 | Next | Validate 25% A0 gate |
| TRAIN-003 | Gated | Introduce A1/A2 pilot if gate met |
| INFRA-002 | Local acceptance | Dashboard lineage, readable charts and death-floor distribution; 14 unit tests passed in shared workspace; verify local v2.1 appearance and refresh, then selectively commit |
| INFRA-003 | Parallel workflow | Agents can prepare code/research offline; GPU training experiments still need Tyler's hardware or an explicitly approved external compute environment |
| STATS-001 | Backlog; research complete | Eval-only source inspection, prototype and performance gate |
| VAL-001 | Pending, ongoing priority | Independent game parity and hidden-data audit |
| INFRA-001 | Backlog | Future game-version migration gates; daily patch watch already configured |
| RES-001/002 | Gated | Independent >=50% A10 research trigger |
| RES-003 | Gated | Plateau efficiency experiments |
| APP-001 | Long-term | Contextual stats and post-run coaching |
| EXP-001 | Completed / shelved | Preserve results; normal PPO preferred for now |

## Decisions to record at next doc/Git review

- Preserve normal PPO and the existing difficulty thresholds. Analytics is
  opt-in, non-blocking and evaluation-only until proven safe.
- Do not instrument the training path for card statistics or make additional
  games solely for automatic dashboard refresh. If benchmarks do not meet
  the performance/accuracy gate, disable or abandon.
- Dashboard v2.1 is read-only. Existing tests pass on the supplied fixture;
  local browser and live throughput verification are still pending. Refresh
  every 120 seconds unless a measured reason supports changing it.

Assign the next available DEC-IDs in the actual local decision log rather
than overwriting any later decisions. No training configs, checkpoints, logs,
or game files are included with this roadmap update.
