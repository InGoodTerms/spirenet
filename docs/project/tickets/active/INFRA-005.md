# INFRA-005 — Restricted local execution queue

Status: ACTIVE — V3 authorized, remote real-GPU launch verified; terminal duration/stop/evaluation and pre-login restart tests pending.
Goal: let Tyler request verified local operations through GitHub without installing a new OS package or exposing a shell.
Reason: this browser conversation has GitHub but no local PC execution context. The connected CLI is available locally. Keep raw checkpoints, game files and logs local.
Dependencies: SAFE-001, INFRA-004, DEC-020, INFRA-003.
Scope: owner-authenticated short-lived status/resume messages with a locally approved configuration; actual remote resume opt-in only after local gates; no arbitrary commands.
Acceptance: see [pilot runbook](../../remote-dispatch.md); verify replay prevention, authentication, fail-closed preflight, checkpoint protection, thermal stop and live ROCm end-to-end run. No interruption to active training.
Tests: 15 offline checks passed and live V2 staging, isolated CPU tests, and documentation deployment passed on CachyOS. GPU and restart behavior remain unverified.
Remaining: SAFE-001 and INFRA-004, read-only checkpoint/run inspection, preflight, explicit local GPU authorization, bounded launch/stop/eval, separate experiment creation, fault testing and restart verification. No arbitrary shell access.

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

## Owner priority — 2026-12-30
Tyler requests the manager be able to operate the project from this chat without repeated local relay. This takes precedence over another long training session. Prepare one reviewed upgrade covering read-only run/checkpoint/thermal inspection, explicit approved launch profiles, bounded resume/experiment, graceful stop and evaluation, and report sanitized results. Keep STOP until checkpoint and stop event are checked; use a fresh distinct smoke run or explicitly reviewed resume. Complete SAFE-001/INFRA-004 and test with a short real ROCm run before enabling unattended experiments. Local opt-in is required because the existing V2 worker cannot modify its own service permissions or install a successor. No sudo, arbitrary shell, auto-retries, secret publication or deletion of checkpoints. Verify user service recovery/restart separately. Owner can revoke access by disabling the user unit.

## V3 implementation — 2026-12-30
Added [V3 runbook](../../remote-training-v3.md), local consent installer and user service, strict owner queue actions for profile enrollment, inspection, preflight, distinct experiment, exact managed STOP and real-host evaluation. The owner explicitly approved public aggregate model values only. Local baseline and source checkpoint copies protected; 600 s pilots until clean duration, remote-stop and real evaluation gates, then 8 h maximum. 15+8 offline unit tests, Python/shell/unit syntax verified in cloud; no Torch/game/ROCm available here. GPU and actual V3 service not yet verified. No stable trainer code changed; SAFE-001/INFRA-004 still open broadly. Reviewed installer commit 1ca28d834bc6f21b52a48204dad0ea92294940b9. Owner must authorize local bounded GPU unit once, then manager can send fixed profile enrollment without new local commands.

## V3 local acceptance and next actions — 2026-12-30 17:18 ET
- [V3 capability](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8236220717), [profile enrollment](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8236228816) and [preflight](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8236242741) verified; protected baseline, checkpoint, host and ROCm checks passed.
- [600 s launch](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8236250577) verified at 17:12 ET; [inspection](https://github.com/InGoodTerms/spirenet/pull/2#issuecomment-8236284535) v19721 / 82,849,466 samples. No terminal result verified at this snapshot. This is not a new win-rate measurement.
- Owner requested one 28,800 s ordinary PPO continuation. Existing one-time manager follow-up at 17:25 ET now includes clean duration, explicit remote stop and completed real-host dev evaluation gates, then exactly one 8 h launch from verified latest managed checkpoint if all pass; any missing/failing gate stops progression. No curriculum changes, no duplicate jobs, no original STOP removal.
- User unit is enabled by installer with Restart=on-failure and default.target. Pre-login startup needs local verification of loginctl Linger and, if not enabled, explicit local `loginctl enable-linger "$USER"` (authorized user, no remote arbitrary shell); GitHub keyring/network availability before login is unverified. Reboot only after idle; verify owner-authenticated fresh capability/status without opening Codex, then record pass. No auto-resume after unexpected shutdown; unresolved inflight marker fails closed.
- Daily Training Validation Agent now scheduled, with weekly research screening; all agents remain read-only except explicitly authorized manager queue operations. No private artifacts transmitted. Broader SAFE-001/INFRA-004 remain open.

## 2026-12-31 handoff
Remote v3 bounded status/preflight/manual stop/real eval and reboot reconnection were verified in session; dashboard owner confirmed. The 8 h pilot was superseded; no pending training dispatch. The later local 3.5 h mixed experiment was not dispatcher-managed. Do not infer its state from remote dispatcher status. Infrastructure & Dashboard Agent owns review. Remaining work: operator-selected bounded mixed-curriculum profile, independent thermal fault/stop validation for new profiles, explicit opt-in, fail-closed checks and no automatic training resume. No unrestricted shell or autonomous GPU jobs. Historical source: feature/infra-training-dispatch. No code/deployment implied.
