# Local runbook (fish)
Run in Konsole on Tyler's Linux PC, one block at a time. This is not remote execution. No new training is authorized by this file. The previous eight-hour launch is obsolete; use the approved experiment plan and personal Konsole reference for new launch syntax.

## Check status after reboot (read-only)
```fish
cd ~/Projects/spirenet
git status --short
pgrep -af 'spire.train|SpireHost'
systemctl --user status spire-dashboard.service
```
No process matches may mean idle; verify before any new job. If the service name differs, inspect user units rather than installing another service. Dashboard auto-start and reboot access were owner-confirmed; remote dispatcher status cannot establish the state of a separately launched local audit experiment.

## Current evidence (read-only)
```fish
set run ~/Projects/spirenet-audit-check/runs/ascension-experiment-v19933
ls -lh "$run/ckpt/latest.pt"
tail -n 1 "$run/metrics.jsonl"
cat "$run/sampling.active.json"
```
Expected clean final result: v22273, 12602.479s, stop reason duration, code 0. Checkpoint is provisional; preserve its lineage. Prior ordinary validated v19813 lives at ~/Projects/spirenet/runs/dispatch-8240691005/ckpt/latest.pt. Pilot v19933 lives at ~/Projects/spirenet-audit-check/runs/ascension-pilot-v19813/ckpt/latest.pt. Verify identities and freeze named copies before using any mutable latest.pt.

## Dashboard and thermal observation
```fish
set run ~/Projects/spirenet-audit-check/runs/ascension-experiment-v19933
test -f "$run/dashboard.html"; and xdg-open "$run/dashboard.html"
sensors
```
If missing inspect metrics, service and process; do not restart training to refresh dashboard. Monitoring is not thermal enforcement. Use tested bounded thermal protection for any future unattended run.

## Manual stop only when explicitly requested
Confirm exact active process, run directory and owner authorization first. For the confirmed active local run, create only its STOP sentinel; wait for final event and checkpoint. Do not touch a completed run merely to test this. Do not remove STOP or resume automatically. Never indiscriminately kill host processes.

## Evaluation
Use pinned identical real host/game/config, immutable checkpoint, greedy EMA and frozen panels with unique tags; check no other GPU work, complete results, zero failures and expected episode counts. A0 validation uses tyler-ironclad-a0-v01150-validation (2048); audit A1/A2 development uses tyler-ironclad-a12-dev (512). Use strict comparator where both results have matching provenance; legacy reports are not retroactively attested. Keep separate sealed holdouts. See VALIDATION.md.
