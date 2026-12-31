# Manager gate review — 2026-12-30 Eastern

Tyler directed the project manager to proactively follow the roadmap, consult independent auditor/research/validation agents for material changes and bugs, and explain proposed departures rather than waiting for reminders. The manager missed surfacing the 25% milestone when the 256-game development result arrived; this is corrected by the new AGENTS.md gate-review rule. No threshold or algorithm change approved by this review.

## Verified state and uncertainty
- V3 remote duration and graceful-stop pilots passed; newest verified candidate v19813, 83,237,106 lifetime samples; source managed job 8240691005. 85/256 A0 real-host development wins (33.20%), mean floor 42.79; not the 2048 milestone panel.
- Prior expanded A0 result: v16074, 501/2048 (24.46%). Tyler is running the same 2048 panel on v19813; result not yet received.
- TRAIN-004 feature code at 6eeb5a1 passed 6 local tests in 1.75s; live per-ascension starts/finishes pending. No production merge or new training authorization.
- Earlier V3 preflight passed (job 8241092932); recheck after reboot. Dashboard autostart not yet verified after reboot.

## Independent reviews and manager decisions
Auditor and training/RL reviewer independently agreed on the following. Accepted:
1. TRAIN-002: require >=512/2048 wins, no infrastructure failures, exact complete panel keys and real host, paired comparison. Borderline threshold evidence merits fresh independent confirmation as specified by existing ticket; no new threshold imposed. Do not substitute 256-dev win rate.
2. SAFE-001 and INFRA-004: read-only preflight before output writes, require explicit valid checkpoint for resume, full metadata/hash/strict tensor and optimizer checks, exclusive new output and single writer. Negative tests must cover missing/corrupt/wrong same-shape vocabulary/catalog/flags and preserve sentinel data. Keep current V3 A0 profile as rollback; it satisfies a narrow bounded path, not generic changed curriculum.
3. VAL-003: current explicit host command does not by itself verify expected per-frame hashes; check complete canonical panel keys, unique episodes and infrastructure failures, actual reset flags and host identity. Existing broader evaluation hardening remains open.
4. VAL-002: test production flags 795 including Forecast/Calc; existing leak-test mapping only derives StructuredRefs, so running unchanged with 795 is not adequate. Fix test mapping, verify meaningful hidden-state perturbations and existing suites; VAL-001/004 remain open.
5. Before mixed training, preserve exact source checkpoint/optimizer; record A0 retention baseline and separate A1/A2 development baselines. Keep ordinary PPO settings, use 80/10/10, verify actual started counts and finished counts separately in short managed pilot and check graceful stop/checkpoint. Existing aggregate started counter is not sufficient; instrument isolated pilot or add reviewed per-ascension start counters outside hot path. Use paired same panels afterward, no automatic promotion. Any retention margin is proposed before results and requires Tyler approval.
6. Reboot only after current eval clean and idle; confirm V3/dashboard user services, hardware identity, checkpoint/host hashes. V3 authorization pins A0 config/code; require a separately reviewed bounded authorization for curriculum, no allowlist/profile bypass.

## Current next action
Await 2048-game evaluation and verify its actual output. Work on remaining safety/validation tickets between GPU experiments. Only after appropriate gates and short mixed pilot pass, run the requested 10,800 seconds. If not ready tonight, report the blocker; do not silently substitute A0 or start an unreviewed curriculum. An ordinary A0 fallback requires explicit user approval.
