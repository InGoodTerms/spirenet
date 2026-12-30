# Local runbook (fish)
Execute commands on Tyler's computer; this document is not a remote control. Confirm the actual path and config before any run. Do not launch concurrent training unless planned.

## Check status
```fish
cd ~/Projects/spirenet
git status --short
pgrep -af 'spire.train|SpireHost'
ls -lh runs/tyler-ironclad-ab-plain-20261229-195930/ckpt/
tail -n 20 ~/Downloads/spire-training-v16074.log
```

## Current continuation
Only run if no training is active and new run directory is not already in use; if existing, inspect metrics/checkpoint and resume that run instead of restarting from the old baseline. Confirm backup file before use.
```fish
cd ~/Projects/spirenet/py
env HIP_VISIBLE_DEVICES=0 python -B -m spire.train \
    --config configs/runs/tyler-ironclad-main-v16074.json \
    --resume \
    --resume-from ../runs/tyler-ironclad-ab-plain-20261229-195930/ckpt/checkpoint-v16074.pt \
    --duration 28800 2>&1 | tee ~/Downloads/spire-training-v16074.log
```
For an existing continuation, use --resume without --resume-from after verifying latest.pt and STOP status. Duration applies per launch. Read the last event in metrics.jsonl for stop code; fish pipeline exit can be tee's status. Triton nanobind shutdown warnings alone are not proof of success/failure.

## Dashboard
```fish
cd ~/Projects/spirenet/py
python -B -m spire.dashboard --run ../runs/tyler-ironclad-main-v16074
xdg-open ~/Projects/spirenet/runs/tyler-ironclad-main-v16074/dashboard.html
```
If missing, inspect training log, metrics and process first. Do not restart blindly.

## Temperature log (separate terminal)
```fish
while true
    echo "===== "(date "+%Y-%m-%d %H:%M:%S")" ====="
    sensors
    sleep 5
end | tee ~/Downloads/spire-temperatures-v16074.log
```
Ctrl+C stops monitor. Check core, hotspot, memory, CPU, thermal throttling and errors.

## Graceful training stop (current run only)
```fish
touch ~/Projects/spirenet/runs/tyler-ironclad-main-v16074/STOP
```
Only touch after verifying that directory is the intended active run. Wait for processes to exit and checkpoint writes to complete. Inspect final event and save numbered checkpoint; remove STOP only immediately before a deliberate resume of that exact run. Never kill all SpireHost processes indiscriminately.

## Evaluation
From py/, verify wrapper is executable and checkpoint exists. Replace VERSION with actual immutable checkpoint version before running:
```fish
env HIP_VISIBLE_DEVICES=0 python -B -m spire.evalpanel eval \
    --panel tyler-ironclad-a0-v01150-validation \
    --checkpoint ../runs/tyler-ironclad-main-v16074/ckpt/checkpoint-VERSION.pt \
    --weights ema --temperature 0 --envs 16 \
    --host-cmd ~/.local/bin/spirehost-eval.sh \
    --device cuda:0 --tag tyler-VERSION-validation
```
Generate new ascension-specific panels when needed. Preserve JSON summary and seed-level outcomes locally; commit compact summaries only.
