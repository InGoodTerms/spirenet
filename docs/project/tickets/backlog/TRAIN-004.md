# TRAIN-004 — Effective curriculum sampling
Status: backlog (high; before TRAIN-003)
Goal: verify actual A0/A1/A2 sampling matches intended weights.
Reason: train.py:2683–2691 omits lineup_ascensions in generated sampling file; actor.py:337–351,387–389 gives preserved per-lineup overrides priority. Supplied config explicitly overrides IRONCLAD to A0 only.
Dependencies: DEC-016, TRAIN-002, SAFE-001.
Acceptance: test 10,000 sampler draws for intended distribution; show global/overrides/resolved distribution; preserve explicit clearing; verify sampling.active.json and observed episode proportions. Separate config, preserve baseline, evaluate retention.
