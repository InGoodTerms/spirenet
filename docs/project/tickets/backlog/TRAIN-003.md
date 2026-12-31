# TRAIN-003 — A1/A2 curriculum

Status: isolated research experiment and paired evaluations completed; promotion pending

## Goal
Introduce a small A1/A2 mix from strongest A0 checkpoint.

## Reason
Develop harder-difficulty strategy without catastrophic forgetting.

## Acceptance criteria / evidence
TRAIN-002 first; SAFE-001, TRAIN-004, INFRA-004, real-host safeguards from VAL-003, and production-flag hidden-information gate VAL-002 before promotion. Baseline A0/A1/A2 assessments, new config and separate checkpoint, verify resolved sampling and actual episode proportions, repeated A0 and harder-difficulty eval, documented promotion or rollback. VAL-001/004 independent parity remains a priority; no unsupported fidelity claims.

## 2026-12-31 evidence
Owner authorized isolated pilot and 3.5-hour experiment before all promotion gates closed. v19813 baseline preserved, v19933 pilot and v22273 candidate saved. Actual mix verified (TRAIN-004). A0 v22273 711/2048 vs v19813 626/2048 (p=0.000296659); A1 102/256 vs 100/256 (p=0.90065); A2 99/256 vs 91/256 (p=0.40296). Reused dev panels, no causal curriculum advantage or fresh holdout claim. A0 comparison uses legacy comparator; modern metadata gates and remaining safety/fidelity acceptance remain open. No promotion or next run until separately authorized.
