# TRAIN-002 — Confirm 25% A0

Status: 25% numerical threshold passed; paired-key comparison and VAL-003 evidence pending.

## Goal
Evaluate the next checkpoint on expanded A0 panel; confirm fresh evidence when needed.

## Reason
Gate first ascension curriculum change.

## Acceptance criteria / evidence
2048 complete real-host episodes; no infrastructure failures; rate and paired comparison recorded. Confirm >=25% and no unexpected regressions before progression, with independent validation if borderline. This is a repeatedly used development panel, not a blind final claim. Record checkpoint and panel identity; see VAL-003.

## 2026-12-30 local evaluation result (Tyler-supplied terminal output)
- Candidate v19813, managed source job 8240691005; explicit EMA/greedy, real-host command, 16 environments, fixed panel tyler-ironclad-a0-v01150-validation.
- Tag tyler-v19813-validation; 2048/2048 complete; 626 wins (30.56640625%), 95% interval 28.6091–32.5965%, one-sided lower bound 28.9185%, mean floor 42.2764; no reported failures.
- Previous v16074: 501/2048 (24.4629%), mean floor 41.5483. Aggregate difference +125 wins / +6.1035 percentage points. Both used the named expanded development panel. No raw seed data uploaded; exact canonical keys, paired comparison, and real-host per-frame hash evidence remain to verify.
- Numerical gate >=512 wins is exceeded by 114; this is not a borderline result. Do not mark remaining curriculum safety gates complete or launch changed training solely on this result.
