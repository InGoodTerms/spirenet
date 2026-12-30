# SAFE-001 — Safe resume and run-directory protection
Status: backlog (high; next inter-session priority)
Goal: fail closed if an explicitly or implicitly requested resume checkpoint is missing/invalid; prevent silent fresh initialization or log overwrite.
Reason: train.py:1492–1549 and 2347–2385 permit missing implicit checkpoint and mutate run data before load. No evidence current model lost progress.
Dependencies: DEC-016, INFRA-004.
Scope: preflight before writes; protect existing run directory and exclusive writer; preserve explicit resume-from into new experiment directories.
Acceptance: missing/invalid/incompatible resume fails with readable error before changing logs/checkpoint/metadata; intentional new runs and restart still work. Regression tests on temporary paths and local smoke; no active checkpoint edits. Document recovery.
