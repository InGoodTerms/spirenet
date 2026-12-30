# Post-audit implementation plan — 2026-12-30

Source audit: archive commit 6814d7151b79cdfcd0a4cec8427602ce4f61c80e.
Detailed report: spirenet-source-audit-2026-12-30.md (separate audit artifact).
This update is documentation only. No source fixes, training benchmarks, local
checkpoint changes, or GPU tests are claimed. Last verified expanded A0
result: v16074, 501/2048 (24.46%); current run has not been independently
evaluated in the material supplied. Maintain ordinary PPO until session end.

## Order of work
1. Finish TRAIN-001 normally. Verify terminal stop/checkpoint, back up immutable
   weights/optimizer; confirm local branch and config; evaluate actual saved
   checkpoint in real host using existing 2048 panel (TRAIN-002). If marginal
   or ahead of schedule, confirm with independent seeds; do not infer a result.
2. Before curriculum or next unsafe resume/version transition, implement
   SAFE-001, TRAIN-004, INFRA-004, real-host safeguards in VAL-003 on a
   separate branch; test missing/invalid checkpoints, same-shaped incompatible
   vocab/catalog, and actual sampling. Until fixed, explicitly verify checkpoint
   exists, use new experiment run names, and specify real host.
3. VAL-002: test exact production reset flags (795 in supplied config) and
   tokenized public observations for hidden-state invariance before A1/A2
   promotion. VAL-001/004: obtain missing site-table/replay evidence and
   compare public actual-game/play traces. Do not claim independent fidelity
   until evidence exists; investigate any mismatch before proceeding.
4. PERF-001 after training stops: short repeated paired runs from identical
   checkpoint and optimizer; hold environment count at 32, change min_group
   1->4 (include 2 if useful) or max_wait_ms .3->.6/1.0 separately.
   Use 5–10-minute steady-state windows, exclude startup. Verify native
   tokenizer availability. Target >=5% repeatable wall-clock samples/hour
   improvement with no material quality/health regression. The 676 decisions/s
   median and ~4.5 inference group size came from prior logs, not new benchmarks.
   No claim of improvement before measurement. PERF-002 (learner BF16) separate;
   actor already uses BF16. Graph/async changes only after numerical/lifetime
   verification and approval.
5. DASH-002 offline: cache completed logs, tail active log and preserve exact
   counters; measure live watcher overhead in controlled windows. Existing
   Dashboard Pro v2.3 and prior STATS-001 rules remain. No automatic extra games
   or live-training card capture; if <=2% performance tolerance not demonstrated,
   don't enable analytics/cache optimization in production.
6. Follow existing curriculum thresholds with measured A0 retention and
   harder-ascension evaluations. Do not reopen boss practice now. At independently
   verified 50% A10, explore AgentOWL and BEACON in independent experiments;
   at plateau consider RES-003. At >=90% A10 use a fresh blind panel and
   then evaluate transfer to remaining five characters individually.

## References and identifiers
Existing INFRA-002 is dashboard work and INFRA-003 is parallel-agent workflow
from the earlier dashboard/card-statistics update. The audit report used the
provisional identifier INFRA-002 for compatibility; use **INFRA-004** instead.
All other audit ticket identifiers match the report. The current plan does not
assume any runtime issue was fixed. Reference the older dashboard update for
card-art/gating details and preserve existing local decisions.
