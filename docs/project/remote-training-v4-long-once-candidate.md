# V4 one-use, ten-hour continuation candidate — 2026-12-31

This is a separate worker bundle, not a new trainer. It must be reviewed locally and
must not replace the pinned detached trainer worktree, the V3 service or enrolled
profile. Pilot-only V4 is the rollback; no changes to production, game assets or
checkpoint lineage. No installation or launch occurs merely by checking out this code.

## Requirements and scope

The owner requested one 10-hour ordinary PPO continuation, with existing fixed
Ironclad sampling (80% A0 / 10% A1 / 10% A2), normal observations (RESET 795),
identical PPO/reward/model/tokenizer/optimizer settings, real low-memory host,
and all registered frozen panels excluded from training. The basis is the *timed*
600-second pilot's clean final checkpoint, never the separate manual-STOP pilot,
the production checkpoint, or an arbitrary path. No curriculum escalation or
promotion is implied by authorizing a run.

Before local authorization, finish these distinct V4 jobs, sequentially:

1. A full 600-second duration pilot, with all three ascensions observed, clean
   stop/final event, successful full CPU optimizer restore, and immutable baseline.
2. Another 600-second bounded pilot, manually STOPped by exact job ID while
   running. Verify clean `stop_file` outcome, progress and all ascensions.
3. Complete A0 (2,048 episodes) and A1/A2 (512 episodes) real greedy EMA frozen
   evaluations on the timed pilot checkpoint. These are development panels, not
   independent final holdout evidence. Win rates are reported, not used to
   automatically advance the curriculum.

Local authorization verifies the four exact owner-selected IDs, private receipts,
original config and source hashes, version/update/sample progression, single-start
chronology and final checkpoint event matching loaded bytes, absence of failure
markers/actor errors, sampling version, observed ascensions, training-seed
exclusion, strict raw evaluation episode coverage and aggregates, config/RESET/
mask/host metadata. It snapshots the timed-pilot bytes read-only and repeats the
CPU checkpoint, real-host boot and ROCm/resource preflight. The permit binds the
five worker scripts, profile and evidence hashes, and expires after two hours.
It is consumed once **before** launching. An aborted or crashed attempt cannot
be retried remotely or automatically. Do not delete failed permits or inflight
markers to bypass review.

## Local activation (after all four acceptance jobs)

Keep the existing pinned trainer at `~/Projects/spirenet-mixed-v4`; do not check
out this branch there. In the terminal with the existing Python/ROCm environment,
after the pilot-only worker confirms idle, Ctrl+C that foreground worker. Keep
`spire-dispatch-v3.service` stopped during mixed V4 operation.

Fetch the reviewed candidate commit into a **separate detached worker worktree**
and run the candidate from there with the existing interpreter. For example
(substitute the reviewed exact commit and four verified job IDs):

```sh
git -C ~/Projects/spirenet-mixed-v4 fetch origin feature/mixed-v4-long-once
git -C ~/Projects/spirenet-mixed-v4 worktree add --detach ~/Projects/spirenet-mixed-worker-long REVIEWED_FULL_SHA
cd ~/Projects/spirenet-mixed-v4/py
python -B ~/Projects/spirenet-mixed-worker-long/py/scripts/remote_dispatch_v4.py --authorize-long --duration-pilot TIMED_ID --stop-pilot STOPPED_ID --eval-a0 A0_EVAL_ID --eval-a12 A12_EVAL_ID
```

Only if authorization succeeds:

```sh
python -B ~/Projects/spirenet-mixed-worker-long/py/scripts/remote_dispatch_v4.py --serve
```

Fresh owner queue request after readiness, with the same authenticated envelope:

```json
{"action":"mixed_long","seconds":36000}
```

No configurable duration, source, path, arbitrary command or model parameters.
Existing exact `mixed_stop` remains available. An early manual STOP is recorded
as partial duration, not a completed ten-hour run; it still consumes the permit.

The watchdog checks thermal identity/thresholds, panel manifest and sampling
at the existing cadence, plus learner version/sample progress (600-second
stall budget), free disk (20 GiB admission / 10 GiB running floor, plus 10,000
free inodes where supported), and deadline (36,000 seconds plus two-minute
cooperative shutdown grace). Watchdog/control-plane failure requests scoped STOP
and keeps worker ownership during cooperative drain. No force-kill. A hard
power/OS/process failure can still defeat cooperative shutdown; a live worker
and normal sensor behavior are required. A safety fault cannot produce a success
receipt. Periodic concurrent eval is disallowed; evaluate separately after a
verified final checkpoint. Final progress and full clean-stop provenance must
match before success. Output is a unique `mixed-dispatch-JOBID` branch run; both
source checkpoints preserved, raw data private.

## Verification and limits

Synthetic tests cover exact long grammar, bounds, four receipts and source
choice, stale/failed final checkpoint and evaluation tamper, local authorization
without launch, immutable snapshot, one-time consumption/launch, and stall/disk
faults. The existing V3 and V4 tests are retained. Run:

```sh
python -B -m unittest discover -s py/tests -p 'test_remote_dispatch*.py'
```

This is **not** actual ten-hour training or proof of real thermal/disk failure
behavior. Local acceptance/authorization and worker readiness are prerequisites
to the queue request. A failed gate needs inspection; no bypass. No automatic
production promotion or curriculum escalation follows a successful run.
