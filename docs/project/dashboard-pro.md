# Training Dashboard Pro — INFRA-002 implementation candidate

## Purpose
Provide a read-only view of training progress across the chosen model lineage,
with clear separation between sampled training performance and frozen-panel
evaluation. It is an optional companion to the original dashboard; neither
the trainer, model, configuration, original dashboard nor metrics are edited.

## Installation and running (Tyler's local repository)

From the repository root, extract the package with `unzip -n` to avoid replacing
existing files. In a separate terminal:

```fish
cd ~/Projects/spirenet/py
python -B -m spire.dashboard_pro \
    --run ../runs/tyler-ironclad-4m-rocm-v01150-r1 \
    --run ../runs/tyler-ironclad-ab-plain-20261229-195930 \
    --run ../runs/tyler-ironclad-main-v16074 \
    --eval-dir ../eval/results \
    --key "IRONCLAD|A0" \
    --out ../runs/tyler-ironclad-main-v16074/dashboard-pro.html \
    --watch 60
```

Open `dashboard-pro.html` in a browser. Stop the dashboard watcher with Ctrl+C;
the trainer in another terminal is unaffected. Without `--watch 60`, a one-off
snapshot is generated. Browser refresh follows the watcher interval. No external
web services, web server or extra Python package required. Each refresh parses the
selected logs on CPU; use a longer interval if that becomes costly.

## Lineage contract

- List only the chosen runs in oldest-first order. Do not list the rejected
  boss-practice branch (its evaluation can be shown as an outside experiment).
- `samples_seen` and model versions carry forward in checkpoints. Do not add
  inherited cumulative model samples from multiple runs.
- For distinct run directories, add each run's last local decisions, games and
  elapsed time once. Rolling win rates are not accumulated.
- If a parent later trained past the actual checkpoint used for a child, select
  the ancestor cutoff using `--run PATH::VERSION`. The tool requires an exact
  train record at the cutoff rather than guessing the cumulative counters.
  Version ordering detects some overlaps but cannot prove checkpoint identity;
  verify provenance manually.
- A truncated log can expose cumulative counters but not complete interval
  win/loss history. The monitor displays unknown values instead of inventing
  data. Incomplete trailing lines from live appends are skipped; malformed
  complete lines fail visibly. During a failed refresh, last good HTML remains.
- Validation is attributed by the run/ checkpoint path and version plus the
  selected character/ascension key. Compare like-for-like panel and policy.
  Reused validation panels are development evidence, not independent blind tests.

## Acceptance checks
```fish
cd ~/Projects/spirenet/py
python -m unittest discover -s tests -p test_dashboard_pro.py
```

The development fixture used uploaded historical metrics and only the last 200
lines of the current run, not a live link. The selected line had 69,826,061
decisions and 282,182 games; the latest train report had model version 16,610
and 69,766,050 learned samples. The normal A/B validation was 501/2048 wins;
the alternative boss branch was 415/2048 and excluded from main totals.
No physical GPU temperature is inferred from model process memory data.
Manual browser inspection and local trial alongside the trainer remain acceptance
steps. After acceptance, commit the three new files and update INFRA-002 in
the local project ticket tracker.
