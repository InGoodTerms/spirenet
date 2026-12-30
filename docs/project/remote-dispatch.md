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

## V2 project operations (2026-12-30)

The owner authorized a project manager workflow from the browser, without repeating
local terminal instructions. The local worker is still not a general shell.
The status-only worker cannot install or upgrade itself; one local bootstrap is
required, then routine operations can be requested through the existing PR queue.

New strict actions (each on the second line after `SPIRE_JOB_V1`):
- `{"action":"capabilities"}`: reports enabled features and whether the sandbox
  binary is present (not proof sandbox execution works).
- `{"action":"stage","commit":"<40-character lowercase SHA>"}`: fetch the exact
  requested commit from the fixed fork into a private, detached staging worktree.
  No tracked source, training files, or active checkout changes.
- `{"action":"test","commit":"<SHA>","suite":"dispatch"}` (or `dashboard`):
  isolated CPU-only tests. Bubblewrap is required; read-only source/system files,
  disconnected network, no home mount or GPU, private bounded log and CPU/address
  space limits. No fallback to unsandboxed testing. A successful dashboard suite
  creates a local receipt for the exact commit.
- `{"action":"deploy","commit":"<SHA>"}`: explicit fast-forward only to the
  existing local `port/v0.115.0` checkout, with expected origin URL, no active
  trainer/host, clean tracked working tree, no ignored/untracked overwrite,
  no deletes/symlinks, and only project Markdown and Dashboard Pro sources/tests.
  Dashboard changes require the exact commit's successful local CPU test receipt.
  It does not push, merge unrelated changes, touch training code, or delete files.
  Branch and scope are intentionally narrow; conflicting changes fail closed.

Staging, tests and deployment are blocked while any trainer/host is detected.
Manual concurrent launches/deployments are not supported. No arbitrary shell
arguments, user-provided paths, remote self-updates or sudo. No secrets or raw
logs posted to the public PR. Test and staging data remain within the private
state directory. Do not remove its SQLite database; V2 enrolls existing
comments again once when project operations are first authorized. A malicious
or compromised GitHub owner account remains a residual trust risk; revoke the
service if access should be withdrawn.

### One-time local installation

Fetch the reviewed branch without switching the current checkout. Pin the
reviewed full commit SHA rather than trusting a moving branch head. Verify
the existing dispatcher really is status-only, then stop ONLY that dispatcher
(not a trainer or Codex daemon). If its original user service is enabled,
disable only that service. The installer refuses to proceed while the old
dispatcher holds the worker lock, or its old user service is enabled/active.
Run `py/scripts/install_dispatch_v2.sh` from the exact reviewed commit using
the full SHA as its sole argument. It extracts the reviewed files, runs the
offline tests, verifies the user unit, refuses to overwrite existing v2 files,
and enables the v2 user service at login. No sudo, system package installation,
checkout switch or training interruption. It preserves the durable queue.
If installation is interrupted, inspect existing files/service before retrying;
do not blindly delete them.

Check `systemctl --user is-enabled spire-dispatch-v2.service` and
`systemctl --user is-active spire-dispatch-v2.service`. Send a fresh
capabilities/status job and verify the owner-authenticated reply. When idle,
stage an explicitly approved commit and verify a real sandbox test before
routine deployment. Stop/disable the v2 unit only when no dispatched training
is active, with `systemctl --user disable --now spire-dispatch-v2.service`.
This V2 service does **not** enable GPU resume; previously documented
SAFE-001/INFRA-004 and hardware gates remain mandatory. New experiment
launch (separate output directory, pinned checkpoint, compatible config,
verified cool-down/STOP behavior) is a follow-up, not implemented by V2.

### Verification
15 offline unit tests passed, including a real temporary Git fast-forward
and dirty-tree refusal. Shell syntax and systemd unit syntax passed in cloud.
Bubblewrap execution was blocked by the cloud kernel's namespace restrictions;
real sandbox execution, service installation, restart and deployment to the
actual CachyOS checkout remain unverified. No actual training launched or
changed. Do not claim support on the local machine until separately verified.

