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

## V2 expansion — 2026-12-30
Owner requested browser-directed local project execution (no repeated manual
relay). Implemented owner-authenticated exact-commit staging, isolated CPU
test suites and scoped fast-forward dashboard/docs deployment. V2 user
service enables these operations, not training. Installation requires one
local bootstrap; verify capabilities/status, staging and actual bubblewrap
tests before relying on it. 15 offline checks passed (including temporary
Git repo deployment); real local service and GPU remain unverified.
Next: complete SAFE-001/INFRA-004, verify locally bounded resume, then add
separate experiment/evaluation job profiles with protected checkpoint sources
and unique run directories. Do not silently enable GPU launch through V2.


## V2 local connection verified — 2026-12-30
Owner reported installation complete. Browser-issued [capabilities reply](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235638788) confirmed V2 project and deploy enabled, resume disabled, bubblewrap binary present. [Status reply](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235651033) confirmed trainer/host active, so no local stage, CPU test, deployment or training request was sent. Connection verified; real sandbox execution, actual deployment, login/reboot behavior and GPU training remain unverified. Recheck status once training is safely idle.

## V2 live operation acceptance — 2026-12-30
After owner requested a graceful stop, [status](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235713173) reported no detected trainer/host (not independent checkpoint verification). [Stage](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235725382) successfully fetched reviewed V2 commit 5ce8b63af88ed3030d93200284de0114be7e873a to private worktree. [Sandbox tests](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235737448) passed on actual CachyOS PC. [Docs deployment](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8235761405) succeeded and verified local HEAD ecca3cbe52f3c5c8ce2c739f620fce06c6a57f4c (feature/infra-dispatch-live-proof-20261230, one documentation-only commit from port/v0.115.0). The remote stable ref was not moved. Local checkout is now expected to be ahead by that proof commit; synchronize via authorized Git operation before further promotion. No remote launch, dashboard deployment, checkpoint verification, GPU thermal stop, or reboot behavior tested. STOP preserved. Next: SAFE-001/INFRA-004 and explicit locally approved GPU permissions/profile before a bounded resume; new experiment/eval and graceful-stop operations not yet supported.
