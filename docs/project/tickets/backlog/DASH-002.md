# DASH-002 — Incremental dashboard history
Status: backlog (parallel read-only work)
Goal: avoid reparsing >100MB historical logs each 120-second refresh.
Reason: Dashboard Pro v2.3 rereads full lineage/evaluations; CPU and IO may compete with trainer as logs grow.
Dependencies: DEC-019; earlier INFRA-002 and STATS-001 remain separate.
Acceptance: cache immutable runs, tail active log with partial-line/rotation/truncate handling, retain exact counters/curve extrema/thermal display and user controls; atomic output; stale/generation timing; fixture regression tests and controlled watcher on/off comparison, <=2% throughput regression tolerance. No GPU inference or training changes. Card aggregates opt-in/eval-only.
