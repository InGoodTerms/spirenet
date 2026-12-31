# Current handoff — 2026-12-31 Eastern (supersedes historical status below)

- **Previous ordinary-PPO validated baseline:** v19813, 83,237,106 lifetime samples; managed job 8240691005, checkpoint preserved. A0 fixed development panel: 626/2048 (30.57%) vs v16074 501/2048 (24.46%), paired +6.10 pp (McNemar p=6.47e-8). A1/A2 separate frozen dev panel: 100/256 (39.06%) A1, 91/256 (35.55%) A2, zero reported failures.
- **Highest-performing experimental checkpoint:** v22273, owner-reported clean duration stop (12602.479 s, code 0), 9,855,788 decisions, 2,340 versions since v19933. Isolated local worktree; 27,505 recorded episodes incl 32 shutdowns: A0 22,017 (80.05%), A1 2,747 (9.99%), A2 2,741 (9.97%). Prior 600 s pilot v19933, 512,704 decisions, 1,440 recorded episodes; clean stop. Owner explicitly opted for isolated research-only experiment before full audit closure; no production promotion, deployment or remote V3 profile change. End checkpoint exists per owner report. Paired evaluation v22273 vs v19813 (all complete, zero reported failures, no unmatched keys): A0 711/2048 (34.72%) vs 626/2048 (30.57%), +4.15 pp, p=0.000296659 (313 new-only / 228 old-only); A1 102/256 (39.84%) vs 100/256 (39.06%), +0.78 pp, p=0.90065; A2 99/256 (38.67%) vs 91/256 (35.55%), +3.13 pp, p=0.40296; combined A1/A2 201/512 vs 191/512, p=0.43699. A0 gain supported on reused dev panel, higher ascension gains inconclusive; no causal curriculum advantage established. A0 legacy comparator lacks modern attestations; A1/A2 strict comparator reports real backend. Promotion pending audit and provenance checks.
- **Audit candidates:** local CPU suite 182 passed, 14 skipped, 1 stale Chinese dashboard-label assertion (training assertions in that test passed). Isolated host build succeeded; original obs self-test passed. Explicit 795 suite after harness correction: 1,781 probes, 76,347 correct 20-table frames, zero aborted episodes/restoration failures, 11 P08 mismatches attributed to Skittish internal activation latch. Owner gameplay ruling: Skittish activation is publicly observable combat history, not cheating; no production or model correction requested; test-only candidate remains unapplied unless separately approved. Consult owner on gameplay semantics of future ambiguous audit findings before classification. No encoder changes made. VAL-002/VAL-003/SAFE-001/INFRA-004 remain open where acceptance evidence is incomplete.
- **Remote worker:** V3 manual stop, reboot recovery, real evaluation and preflight passed; dashboard working per owner. V3 only authorizes pinned A0 profile. Latest post-experiment status job 8246506906 reported no trainer/host.
- **Next:** complete A0 legacy metadata guard and remaining audit gates; preserve the owner’s Skittish public-history classification, leave test-only candidate unapplied, then decide whether to promote. Preserve v19813, v19933, v22273 and optimizer. No active training.

## Morning verification — 2026-12-31 Eastern
- Owner terminal evidence: v22273 full checkpoint loads on CPU with weights_only, counters version/updates 22273, lifetime samples 93,593,188, EMA steps 89,091, zero negative staleness samples; optimizer and EMA present, 63.91 MiB. Versioned checkpoint copy created with no overwrite and byte comparison plus matching SHA-256. Fingerprint retained privately, not published here. This is checkpoint inspection, not proof of optimizer restore in a new training run.
- Canonical seed audit: 29,074 recorded episodes across dispatch-8240691005 (129 records), ascension pilot (1,440), and mixed experiment (27,505); zero overlaps with each of the two frozen panels, no missing seeds or duplicate panel seeds. Only inspected records, not whole historical lineage.
- Four result files: 5,120 episodes total, all complete with zero failures and duplicate exact episode keys. Versions, greedy EMA/temperature 0 and RESET 795 match. A1/A2 pair and v22273 A0 explicitly real with matching vocab/catalog hashes; legacy v19813 A0 lacks backend/vocab/catalog metadata. Requested a single new same-panel real evaluation of v19813 under the audited evaluator, not retroactive attestation. No promotion yet.
- Fresh remote status replied worker v3, no trainer/host detected; status is a point-in-time best-effort observation. No launch dispatched.

- Owner completed the same-panel v19813 A0 re-evaluation with the audit evaluator and same real host command: 624/2048 (30.46875%), all complete, zero failures, mean floor 42.2583; compared with legacy 626/2048 (30.5664%). v22273 remains 711/2048 (34.7168%), +4.25 percentage points by point estimate. Strict real-backend paired comparison now reported: 2,048 matched, zero unmatched on either side, 398 both wins, 1,111 neither, 313 v22273-only wins, 226 v19813-only wins, +4.2480 pp, exact McNemar p=0.000205924. This supports a checkpoint improvement on the repeated development panel; not independent holdout evidence or proof of curriculum causality. New A0 baseline result file retained locally. Original historical result unchanged.

---

# Historical archive — 2026-12-30 (US Eastern; not active launch instructions)
This is a handoff snapshot, not a live dashboard. Latest *verified* evaluation: Ironclad A0, checkpoint v16074, normal PPO.

| Metric | Value |
|---|---|
| Game | v0.115.0, commit 5b7e59a8 |
| Branch | port/v0.115.0 |
| Model | ~4M parameters, own weights |
| Best expanded-panel result | 501/2048 (24.46%) |
| Mean floor | 41.5483 |
| Lifetime samples | 67,512,404 |
| Next milestone | Confirm >=25% A0 and pass post-audit safety/validation gates, then pilot A1/A2 |

## Current work
TRAIN-001: Continue ordinary PPO from v16074. New config: py/configs/runs/tyler-ironclad-main-v16074.json; expected output runs/tyler-ironclad-main-v16074/. Planned duration 28,800 s, seed 4244. Config is untracked in the latest git status. Actual current training process and checkpoint creation are **not yet verified**; dashboard open initially failed because dashboard.html did not exist. Check process/log/metrics before restarting. Earlier STOP file in the original r1 run does not affect this new run; avoid deleting STOP files without verifying the target and owner intent.

DOC-001: Documentation installed; initial Git commit prepared. No existing project docs were shown in tracked-file listing (only upstream docs/TRAINING.md and its Chinese translation).

## What is done
Port boot, driver/combat/rooms/events and 21 observation suites passed; ledger, determinism and internal replay checks passed. ROCm initialization workaround and English dashboard committed. 32 environment configuration used for normal training. Expanded A/B test completed; promote plain branch, shelf boss practice. Daily patch watch already configured in ChatGPT (not a repository service).

## Audit update — 2026-12-30
Read-only source audit of archive commit 6814d7151b79cdfcd0a4cec8427602ce4f61c80e completed. All 247 Python files parsed; no game/ROCm runtime tests performed here. A sample near v16610 indicates continued training, not an independently evaluated endpoint. Latest verified score above is unchanged until new evaluation evidence is supplied. Dashboard Pro v2.3 thermal lines were reported working; ongoing native telemetry/throughput verification remains local.

Confirmed static issues: bare resume can fall through to fresh initialization; per-lineup ascension overrides can mask global curriculum changes; leak tests omit production Forecast/Calc flags; compatibility/evaluation checks are incomplete; old deck-fork hashes remain. No confirmed corruption or hidden leak; no model reset justified. Current session remains unchanged. See [audit plan](updates/2026-12-30-source-audit-plan.md) and ticket index. Audit report may be saved separately under audits/.

## Open issues
- Fidelity site-table audit remains incomplete; published inputs unavailable. Replay area oracle not verified (separate internal replay selfchecks passed).
- Independent live-game seed/state parity and broader hidden-information audit remain pending.
- Untracked configurations, practice script, validation panel and bench artifacts require selective review before Git inclusion; do not stage everything.
- No A10 evaluation yet. Earlier A0 panel is a repeatedly used development benchmark, not a fresh final holdout.
