# PERF-001 — Actor batching and native acceleration
Status: backlog (next inter-session benchmark)
Goal: improve samples/hour without changing learning objective.
Reason: uploaded median ~676 decisions/s, ~4.5 mean group at cap32; actor.py:829–840,869–880 eager output sync; :1649–1651,2006–2014 batch formation. Actor inference stage is not pure GPU time.
Dependencies: SAFE-001, INFRA-004; DEC-018.
Plan: verify native tokenizer loading, identical immutable checkpoint/optimizer and separate run dirs, 32 hosts, one variable at a time min_group 1/2/4 or max_wait_ms .3/.6/1.0; repeat steady-state 5–10min windows; existing bench_real_host.py is Windows-oriented and untrained, so use isolated normal training A/B on Linux. Async/graphs separate research, not default.
Acceptance: repeated >=5% sample throughput improvement after startup; same public inputs/objective, no material regression in learning, errors, dropped samples, staleness, RAM/VRAM or thermal health. Record all results; revert if not beneficial.
