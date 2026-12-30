# Dashboard Pro v2 — graph readability

This optional dashboard update is presentation-only. It does not change
SpireHost, training config, model weights, optimizer, action selection or
metrics logging. Update the dashboard module only after stopping its watcher
(Ctrl+C in the dashboard terminal, **not** the training terminal). Use the
same dashboard command and the same run lineage as before.

## Recommended view

- Overview: all recorded history; preserve cumulative totals.
- Learning: most recent 1,000 model updates; trailing 50-update average on
  recorded values, with raw and overlay options. No averaging across runs.
- Decision entropy: combat, map, and card selection initially visible;
  additional decision types selectable independently.
- System: latest 30 minutes of recorded data; use wider ranges as needed.
- Expand charts to inspect rather than crowd the normal grid.
- Preserve chart controls across automatic page refresh, where browser
  storage is available. Use a 120-second watcher interval to reduce CPU/disk work during training.

Range and smoothing are visualization options only; the underlying JSONL
logs are unchanged. Historical points can be downsampled for rendering.
Keep the trainer in its own terminal and do not launch additional GPU work
for this dashboard.

## Card stats research

See [STATS-001](tickets/backlog/STATS-001.md). Card statistics are not included
in v2. The uploaded logs do not contain card identities tied to outcomes.
A separate optional evaluator-only capture will be considered in a future
update, subject to correctness and performance gates. No card artwork or game
assets are included.

## Installation verification

From py/:

```fish
python -m unittest discover -s tests -p 'test_dashboard_pro*.py'
```

Six existing regression tests and five new range tests were verified. On the supplied 114 MB historical fixture, v2 generated in about 4.7 seconds and produced 2.77 MB HTML. V1 took about 3.3 seconds in the same workspace. These are dashboard-only timings, not measurements of training throughput. Browser rendering and on-device throughput still need a local check. The preview is a historical snapshot, not a live link.
