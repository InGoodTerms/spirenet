# INFRA-001 — Version migration checks

Status: backlog

## Goal
Build preflight and compatibility checklist/script for future game updates.

## Reason
Reduce manual porting and prevent silent model incompatibility.

## Acceptance criteria / evidence
Check release/hash/dependencies, localization, vocab/catalog ID preservation, build/boot, ledger, tests, Python smoke, evaluation compatibility; stop on mismatch. Keep original build/checkpoint. No automatic pin changes or acceptance of failures.
