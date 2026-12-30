# Status — 2026-12-30 (US Eastern)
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
