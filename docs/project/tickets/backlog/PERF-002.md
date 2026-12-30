# PERF-002 — Learner BF16 experiment
Status: backlog (after PERF-001, separate)
Goal: test if ROCm learner mixed precision improves samples/hour.
Reason: learner.py:884 uses ppo.bf16 (false in supplied config); actor eager already autocasts BF16.
Dependencies: SAFE-001, INFRA-004, PERF-001; DEC-018.
Acceptance: compare same checkpoint/optimizer/seeds/config except BF16, finite gradients/loss, KL, masks, value behavior, throughput, thermal and repeated full-game eval. No graph/compile changes concurrently. Promote only measured benefit without material regression.
