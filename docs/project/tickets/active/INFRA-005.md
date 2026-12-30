# INFRA-005 — Restricted local execution queue

Status: active — pilot only; unattended training not enabled.
Goal: let Tyler request verified local operations through GitHub without installing a new OS package or exposing a shell.
Reason: this browser conversation has GitHub but no local PC execution context. The connected CLI is available locally. Keep raw checkpoints, game files and logs local.
Dependencies: SAFE-001, INFRA-004, DEC-020, INFRA-003.
Scope: owner-authenticated short-lived status/resume messages with a locally approved configuration; actual remote resume opt-in only after local gates; no arbitrary commands.
Acceptance: see [pilot runbook](../../remote-dispatch.md); verify replay prevention, authentication, fail-closed preflight, checkpoint protection, thermal stop and live ROCm end-to-end run. No interruption to active training.
Tests: eight offline unit tests passed in a cloud environment; local GitHub round-trip and hardware checks not run.
Remaining: local enrollment, status round-trip, local failure-path testing, profile review, end-to-end resume, then optional persistent service. Add remote stop/eval and code deployment as separate scoped tickets, not as arbitrary shell access.

## 2026-12-30 status round-trip
Local worker enrolled; manager posted owner-authenticated status job 8235194432 on PR #2. The local worker returned [worker online; trainer/host active](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235203674). Status-only communication verified. No training launch, state change, thermal or real-host validation performed. Remote resume remains disabled; complete local gates before enabling it.
