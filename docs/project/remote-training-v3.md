# V3 bounded project/training dispatcher — INFRA-005

Owner approved browser-directed GPU experiments and publication of aggregate model
version, sample count, evaluation win/loss totals and mean floor on the existing
public PR queue. No raw logs, individual seeds, checkpoints, game assets, paths,
credentials, machine identifiers, or arbitrary shell commands are posted. Keep
full evaluation and training artifacts local.

## Explicit local installation

Fetch feature/infra-training-dispatch without checking it out. Pin the full
reviewed commit and extract its installer. Run the installer as the normal
Linux user, never sudo, with the exact SHA, `--authorize-bounded-gpu` and
`--publish-aggregate`. It verifies the V2 project-only unit, checks no trainer
or host is detected, runs offline tests, stops only V2, installs V3 in
~/.local/lib/spire-dispatch-v3, and enables the V3 user service. On incomplete
installation it attempts to restore V2; preserve partial installation state
and inspect before retrying. It does not launch training or clear STOP.
Do not delete the queue SQLite database. No password, credential or token
written to the service. The fresh enrollment ignores prior queue comments.

The explicit install flags authorize bounded GPU operations, but profile
enrollment and tests remain mandatory. Send a new capabilities job, then the
manager must send a fresh `authorize` job; it fixes the scope to the current
local port/v0.115.0 checkout and known prior mainline run
tyler-ironclad-main-v16074, checks clean stop evidence, copies the full
baseline checkpoint privately (hash-verified, read-only), pins the exact saved
run configuration, actual host spec, binary hashes, vocabulary/catalog and
dev panel. It verifies CPU checkpoint deserialize with weights_only, exact
tokenizer/model/PPO metadata and both model/EMA tensor states, optimizer and
counters present, real host boot (v0.115.0 game hash and matching vocab and
catalog hashes), ROCm RX 9070 XT and identified edge/junction thermal sensors.
A failed authorization preserves partial private artifacts and does not
publish a usable profile. Three failed attempts require local review.
Conservative policy stop thresholds are edge 80C, junction 95C and memory
90C when available (also capped below reported critical); these are project
policy thresholds, not manufacturer ratings or guarantees. Verify real
sensor names/device mapping locally. Hwmon identity change fails closed.

## Commands (second line after SPIRE_JOB_V1)

- {"action":"capabilities"} — enabled permissions and profile status.
- {"action":"inspect"} — baseline checkpoint and clean stop evidence; if authorized, aggregate counters.
- {"action":"authorize"} — one-time fixed-profile enrollment; requires local unit opt-in.
- {"action":"preflight"} — recheck approved profile, resource/thermal and real host compatibility.
- {"action":"experiment","seconds":600} — distinct output run dispatch-JOB_ID; explicit immutable baseline; same PPO config except output, seed and duration.
- {"action":"experiment","seconds":600,"source":123} — continue an explicitly identified, verified managed job (not arbitrary checkpoint paths). A failure cannot promote its result.
- {"action":"inspect","job":123} — read aggregate latest counters of that managed run.
- {"action":"stop","job":123} — request STOP for that exact active managed training/eval job only; never force-kill or stop manual trainer.
- {"action":"evaluate","job":123} — fixed 256-seed approved dev panel, real hosts with expected frame hashes, EMA greedy; unique results and 600s round budget; partial results identified.
- V2 project staging/testing/docs deployment commands still supported and blocked while training/host active.

Initial experiments capped at 600 seconds until a complete duration pilot,
successful remotely requested graceful stop with new checkpoint and complete
real-host evaluation have all passed. Only then allow max 28,800 seconds
per job; explicit source job ID selects continuation. A new run always
preserves original checkpoint/STOP and writes to a new directory; no silent
fresh initialization or overwriting output. Before launch validate actual
source and copy hashes, checkpoint compatibility, free RAM/disk, GPU identity
and VRAM, thermal checks, no other detected trainer/host, and stable tracked
source (only verified permitted docs/dashboard descendants may differ).
Watchdog independently requests STOP on sensor failure, policy threshold,
overdue duration or service shutdown; repeated STOP writes cover trainer
startup removal. No arbitrary command, forced kill or automatic retry.
Systemd has a finite shutdown timeout; abrupt OS shutdown, crash or thermal
hardware failure cannot be guaranteed safe. Do not manually launch other
training while managed work active. Any unresolved inflight marker blocks
new jobs pending local review; no automatic clearing. Host/process detection
is best-effort, not an OS-wide exclusive GPU lock. Thermal or deadline stop
retains outputs but does not promote checkpoint or clear marker.
Full evaluation results retained privately; only opted-in aggregate values
are returned through public PR comments. No automatic model promotion.

## Validation and remaining limitations

23 cloud offline unit tests (15 V2 and 8 V3) pass, shell syntax and unit syntax
verified, Python syntax verified. Cloud has no PyTorch/ROCm nor real game
artifacts; actual V3 compatibility, sensor identity, GPU, eval and service
behavior must be validated locally. V3 wrapper covers narrow remote
launch protection but does not resolve the broader SAFE-001/INFRA-004
bugs for arbitrary manual trainer launches or version migrations. Maintain
independent parity and production observation validation tickets. No
training code changes or unrestricted deployment; wider code deployment
requires separate design/review, and profile is pinned to the current
training contract. Keep normal training paused until short pilots finish.
To revoke local access, disable V3 user service only when managed run has
stopped cleanly. Reboot reconnection must be tested separately.
