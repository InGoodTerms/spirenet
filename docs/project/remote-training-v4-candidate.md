# V4 mixed-profile dispatcher — offline review candidate only

**Do not install or start this candidate yet.** Nothing here changes the installed V3 service, user's checkpoints, GitHub queue, or game. The owner needs to review the integrated trainer and explicitly approve local activation, then test the actual local compatibility and fault behavior. This candidate has no installer or systemd unit.

## Intended scope

- Fixed detached, reviewed clean worktree: ~/Projects/spirenet-mixed-v4. Exact full commit chosen and enrolled locally; no remotely supplied commit or arbitrary paths/commands.
- Fixed source: versioned v22273 checkpoint in the existing isolated mixed experiment run, with explicit locally supplied SHA-256; private read-only copy checked for integrity. No public hash publication.
- Only ordinary PPO with exact existing source model/tokenizer/reward/optimizer settings and real low-memory host; fixed Ironclad 80% A0, 10% A1, 10% A2 and explicit empty per-lineup overrides. Require RESET 795, no hidden-bit or migration change; this is not new fidelity evidence.
- All registered frozen panels across production, audit and mixed worktrees must be copied byte-identically and present. Pin both union and directory membership/content. Canonical aliases accepted for exclusion-only legacy panels, reject canonical duplicates; two owner panels must match intended names and shapes. Depend on separately reviewed trainer `required_eval_panels` gate; no running against the old trainer.
- Separate private V4 profile `training-v4-mixed` and job receipts, output names `mixed-dispatch-JOBID`, unchanged V3 profile, **same** existing V3 queue replay ledger and worker lock. V3 must be idle and locally stopped before an authorized V4 process can acquire that lock. V3 can be restored later without deleting or changing the old profile. Refuse old/new unresolved inflight markers.
- At every service startup, already visible mixed jobs are marked seen; owner must post a fresh request after worker readiness. No auto-resume or automatic launch on reboot. No remote enroll. No V3 legacy experiment, deploy or arbitrary shell commands exposed.
- **600-second maximum pilot training duration in every case**. Two separate jobs can test duration and manual exact STOP from the immutable baseline; no remote continuation, long job, production promotion or automatic distribution escalation in this MVP. Future review can add those separately after actual acceptance evidence.
- V4 eval operates only on a clean verified managed mixed-pilot checkpoint, one fixed panel enum per job, with 1,800-second budget; validate complete real result, exact frozen canonical episode keys, matching hashes/metadata, checkpoint/panel fingerprint and no STOP. A partial result retains inflight marker for review rather than counting as a passed receipt.
- Scoped STOP sentinel, re-created while requested; thermal/missing sensor, deadline, shutdown, sampling edits/missing telemetry and panel manifest changes latch a safety fault, regardless of prior normal STOP. Such a job cannot be verified or clear its inflight marker; runtime/fault termination is cooperative, not a guaranteed hard cutoff. No kill, force-stop or auto-retry. All raw data remains private.

## Queue grammar (after explicit local review/activation only)

Same authenticated owner comment envelope and replay protection as V3, but distinct action values:

```
{"action":"mixed_status"}
{"action":"mixed_preflight"}
{"action":"mixed_experiment","seconds":600}
{"action":"mixed_stop","job":123}
{"action":"mixed_inspect","job":123}
{"action":"mixed_evaluate","job":123,"panel":"a0"}
{"action":"mixed_evaluate","job":123,"panel":"a12"}
```

No paths, commands, config, selected source, model parameters or duration >600 accepted. Evaluation panels are development panels, not independent holdouts.

## Test evidence and limitations

- `python -B -m unittest discover -s py/tests -p test_remote_dispatch_v4.py`: 9 offline policy tests passed; parsing owner/freshness/duplicates/bounds, config restrictions, both inflight markers, aliases and canonical duplicates, panel union/source memberships/shape checks, sampling edit/deletion, exact STOP, fault precedence, and episode exclusion.
- Existing V3 offline tests: 8 passed unchanged.
- Both V4 modules compile. All 19 existing upstream panel fixture files pass exclusion parser (no seed values logged).
- No PyTorch/ROCm, real host, physical sensors, running worker, queue/service switch or real training was tested here. Complete worker orchestration and install/rollback tests still need integration review. A safety stop requests cooperative STOP; impossible to guarantee timely termination on hardware/OS failure. User-held worker lock and process scans are not an OS-wide GPU lock.
- Local source config may differ from the anticipated host path, exact mix or RESET setting; enrollment fails rather than rewriting training semantics or guessing. Exact reviewed integrated trainer must support full CPU optimizer preflight and `required_eval_panels` tuple including every registered basename.
- Game assembly pin does not prove all game dependencies or independent parity; host build and assets must be independently validated. Local game link must resolve to the fixed production game directory. V4 does not build or migrate game data.
- Before further work: independent review of V4 worker lifecycle, live profile root and ROCm compatibility, checkpoint fingerprint match, complete host/build/catalog identity, fault injection for actual startup/STOP/thermal/shutdown and queue recovery, user consent before service change. Do not use this code as evidence of passed local pilot or approval for next duration.
