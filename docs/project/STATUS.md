# Current handoff — 2026-12-30 Eastern (supersedes historical status below)

- **Latest verified candidate:** v19813, 83,237,106 lifetime samples; managed job 8240691005, remotely stopped cleanly with verified checkpoint and original baseline preserved.
- **Expanded A0 validation:** user-reported 626/2048 (30.57%), complete, no reported infrastructure failures; prior v16074 501/2048 (24.46%). Paired comparison: 2048 matched, 0 unmatched, +125 wins/+6.10 pp, McNemar p=6.47e-8. See TRAIN-002. This is a reused development panel; metadata and per-frame hash safeguards remain open.
- **Milestone:** numerical and paired performance portion of 25% A0 reached. Next curriculum is 80% A0/10% A1/10% A2, only after DEC-016 safety/validation gates and short real-game sampling pilot. TRAIN-004 local pytest 6 passed (1.75s); live mix not verified. Feature branch only.
- **Remote worker:** V3 duration and manual stop pilots and 256-game real-host evaluation passed. Owner confirmed reboot; fresh status job 8241417331 replied idle in four seconds, and post-reboot preflight job 8241421900 passed approved checkpoint, real-host boot hashes, ROCm and resource checks. Owner reports dashboard working after reboot (local service state not independently inspected). Existing V3 only authorizes pinned A0 profile.
- **Current work:** SAFE-001, INFRA-004, VAL-003 and VAL-002 candidate fixes/review; protect v19813 and optimizer. No GPU training active or authorized on changed curriculum yet. Owner requests 10,800-second mixed pilot after clearance and reboot. Do not silently substitute A0 or bypass gates.

---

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
