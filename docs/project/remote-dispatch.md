# Local training dispatch pilot (INFRA-005)

This is a restricted worker, NOT arbitrary terminal access or a self-hosted Actions runner. It runs on Tyler's Linux user account (no sudo) and reads authenticated GitHub PR comments through the installed gh client. The public fork has issues disabled. Use the training-dispatch PR as the designated pilot queue. A private dedicated queue is preferable if more detailed reporting is needed.

## Safety
- Fixed repo and authenticated owner (numeric GitHub user ID plus login plus OWNER association), strict JSON schema, no remote paths/commands/configs, no edited or >10-minute-old requests, durable SQLite at-most-once claim before action, skip all pre-enrollment comments.
- Status mode is the default. Run it first; it cannot launch training. Only the explicit local --allow-resume flag and a private owner-approved profile enable bounded resumes. Do not enable until SAFE-001, INFRA-004 and the real local preflight/thermal checks are verified.
- A public comment exposes a coarse result (including whether a trainer/host is detected); no raw metrics, checkpoint data, machine identifiers, paths, errors or secrets are posted. Local logs are private. Do not send credentials or checkpoint paths in job comments.
- Resume is fixed to the locally pinned checkout/commit/config digest/run, clean tracked files, clean prior trainer stop event, no STOP, existing checkpoint, no detected trainer/host, enough disk/RAM/VRAM, ROCm RX 9070 XT and identified GPU thermal sensors. It backs up latest.pt by copying to an exclusive path and comparing digests, and uses explicit --resume-from. A thermal failure or overtime creates STOP, never force-kills. If STOP exists, a human must review and clear it deliberately. No automatic retries, retries after restart or fresh training.
- Process scanning is a best-effort guard; the single-worker lock does not prevent manual launches. Do not run manual training while resume-enabled mode is active. A killed worker or OS shutdown can interrupt monitoring; this is not a guaranteed hardware safety controller. Hardware protection and local supervision remain necessary.
- No remote live stop, remote source-code updates, evaluation, or resume-enabled boot persistence in this pilot. Optional status-only login service below. No automatic branch promotion. Disable worker when not needed. For a worker interrupted during training, inspect processes/checkpoint before further action.
- The worker starts training from an explicitly reviewed profile; it cannot itself verify full game fidelity or all checkpoint compatibility. No real GPU/host tests in cloud. Normal command and GitHub connection are not proof of successful deployment.

## Pilot enrollment
From the current checkout, fetch the reviewed branch without checking it out. Extract the script outside the training tree, then run the status-only worker with the PR number:
```fish
cd ~/Projects/spirenet
git fetch origin feature/infra-training-dispatch
mkdir -p ~/.local/bin
git show FETCH_HEAD:py/scripts/remote_dispatch.py > ~/.local/bin/spire-dispatch.py
chmod 700 ~/.local/bin/spire-dispatch.py
python -B ~/.local/bin/spire-dispatch.py --pr PR_NUMBER
```
Replace PR_NUMBER with the actual designated PR. Keep this terminal open until a response is verified. First run enrolls existing comments without executing them. Post a new owner-authenticated comment consisting of two lines:
```text
SPIRE_JOB_V1
{"action":"status"}
```
Expected result: the worker sees the comment and posts a coarse result on that PR. Ctrl+C ends status-only polling. If resume is later enabled, do NOT use Ctrl+C to interrupt training; use the verified local STOP procedure.

## Future resume enablement (not active)
Construct private locally reviewed JSON with root, branch, commit, relative config path under py/configs/runs, config_sha256, run_name, max_seconds (at most 28800), min_ram_gib, min_vram_gib, sensors (each with absolute /sys/class/hwmon/hwmonN/tempM_input path, driver, label, resolved device_path, max_c). Confirm actual sensor paths/thresholds and reserve resources on the RX 9070 XT. File permissions 0600. Review config and actual checkpoint; never guess a run directory. Then explicitly invoke --allow-resume --profile /private/local/profile.json only after local validation.

Owner comment syntax: SPIRE_JOB_V1 on its own line plus {"action":"resume","seconds":600}. No more than 8 hours; local limit can be lower. Run is refused if previous clean stop cannot be proven. The job expires after ten minutes instead of unexpectedly starting when the machine comes back online. Jobs claimed before failures are not automatically retried.

## Testing
Offline command: python -B py/tests/test_remote_dispatch.py. Unit tests cover trust metadata, malformed/edited/stale jobs, replay, exact exclusive backup, coarse reporting and invalid sensor input.
Acceptance for pilot: successful owner status round-trip, unauthenticated/malformed comments rejected without actions, no impact on current training. Acceptance for enabling resumes: end-to-end bounded resume on local hardware after safety/compatibility tickets, validated thermal stop and failure paths, confirmed no duplicate trainer, verified final checkpoint and local stop record. Only then consider systemd user service and additional fixed commands.

## Optional status-only service at login
A reviewed systemd user unit is supplied at `py/configs/services/spire-dispatch.service`. It has no --allow-resume flag, no sudo and no system-wide changes. Before enabling, fetch the feature branch, verify the unit and the local Python/gh PATH, stop ONLY the existing foreground status-only dispatch worker (do not stop training or any Codex process), copy the unit under ~/.config/systemd/user/, and run systemctl --user daemon-reload followed by systemctl --user enable --now spire-dispatch.service. Verify is-enabled/is-active and journal; send a fresh status job only after the local service is active. Do not change the training checkout, enable lingering, or install a resume-enabled service. If authentication is unavailable at login, inspect the journal; do not save tokens into the unit. To disable, systemctl --user disable --now spire-dispatch.service. Unit syntax verified in cloud; installation and boot behavior must be verified locally.
