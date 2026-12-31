# TRAIN-002 — Confirm 25% A0

Status: performance milestone passed (reported 2048 complete, zero failures, 2048 matched pairs); remaining provenance/VAL-003 safeguards pending.

## Goal
Evaluate the next checkpoint on expanded A0 panel; confirm fresh evidence when needed.

## Reason
Gate first ascension curriculum change.

## Acceptance criteria / evidence
2048 complete real-host episodes; no infrastructure failures; rate and paired comparison recorded. Confirm >=25% and no unexpected regressions before progression, with independent validation if borderline. This is a repeatedly used development panel, not a blind final claim. Record checkpoint and panel identity; see VAL-003.

## 2026-12-30 local evaluation result (Tyler-supplied terminal output)
- Candidate v19813, managed source job 8240691005; explicit EMA/greedy, real-host command, 16 environments, fixed panel tyler-ironclad-a0-v01150-validation.
- Tag tyler-v19813-validation; 2048/2048 complete; 626 wins (30.56640625%), 95% interval 28.6091–32.5965%, one-sided lower bound 28.9185%, mean floor 42.2764; no reported failures.
- Previous v16074: 501/2048 (24.4629%), mean floor 41.5483. Aggregate difference +125 wins / +6.1035 percentage points. Both used the named expanded development panel. No raw seed data uploaded; paired comparison received below; exact reset metadata and real-host per-frame hash evidence remain to verify.
- Numerical gate >=512 wins is exceeded by 114; this is not a borderline result. Do not mark remaining curriculum safety gates complete or launch changed training solely on this result.

## Paired comparison (Tyler-supplied terminal result)
- 2048 matched A0 pairs; unmatched_a=0, unmatched_b=0. Both won 298, neither won 1219, newer-only 328, older-only 203. Difference 0.06103515625; exact McNemar p=6.472553378285266e-08.
- Performance criterion is clearly reached on the reused validation panel, not an independent final holdout. No change to curriculum safety gates. Independent reviewer confirmed numerical threshold; metadata and explicit hash checks remain separate from this reported comparison.
