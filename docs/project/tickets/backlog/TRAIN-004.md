# TRAIN-004 — Effective curriculum sampling
Status: implementation candidate; CPU contract checks and local sampling integration suite passed; real-game recorded distribution verified in isolated experiment; promotion pending.
Goal: verify actual A0/A1/A2 sampling matches intended weights.
Reason: generated sampling.json omitted lineup_ascensions; preserved per-lineup overrides took priority over global edits. Supplied config explicitly overrides IRONCLAD to A0 only.
Dependencies: DEC-016, TRAIN-002, SAFE-001; INFRA-004 and VAL-003 for run eligibility; VAL-002 for promotion.
Acceptance: 10,000 sampler draws for intended distribution; show global/overrides/resolved distribution; preserve explicit clearing; verify sampling.active.json and observed episode proportions. Separate config, preserve baseline, evaluate retention.

## Candidate evidence
- Generated template now explicitly serializes lineup_ascensions. Missing key still retains configured override; explicit [] clears it.
- sampling.active.json and sampling event now also report effective_lineup_ascensions (normalized conditional probabilities), the actual distribution used by the actor.
- CPU extracted-definition checks reproduced the original missing-template failure, then passed. Two 10,000-draw samples: 7968/998/1034 and 8031/980/989 (A0/A1/A2). Invalid edits leave last accepted distribution.
- Tyler supplied the local CachyOS terminal result for detached feature commit 6eeb5a17d7cbc076b777c1f5455c16b5442d9036: `python -B -m pytest -q tests/test_lineup_ascensions.py` — 6 passed in 1.75s. All existing and new sampling tests passed without switching the production checkout.
- 2026-12-31 owner evidence: 10-minute pilot v19933, 1,440 recorded episodes (80.49/9.86/9.65% including shutdowns), followed by v22273 isolated 12,602.479 s clean stop, 27,505 recorded episodes (80.05/9.99/9.97%). sampling.active.json confirmed explicit cleared override and intended mix. Actual recorded episode mix verified; separate start-by-ascension telemetry and all promotion gates remain subject to review. No production deployment.
