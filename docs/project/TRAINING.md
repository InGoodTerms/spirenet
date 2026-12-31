# Training
Historical pre-dispatch baseline checkpoint: runs/tyler-ironclad-ab-plain-20261229-195930/ckpt/checkpoint-v16074.pt (named backup requested; verify exists). Original latest.pt in the same run directory is the source of the backup. Separate boss result v15823. Both derive from v14852.

Baseline: ordinary PPO, 1 actor / 32 environments, FP32, CUDA graphs/compile/NVIDIA blocking synchronization off for our ROCm setup; 4,096 iteration samples, minibatch 1,024, microbatch 128, checkpoint interval 60 s in original local config. Actual JSON is authoritative. Removal-rating table disabled in our port because old vocabulary hash mismatches; rules mask mode used. Do not assume current experimental configs have identical settings: diff them before running.

## Recorded A0 history
| Version | Wins / n | Rate | Mean floor | Panel |
|---|---:|---:|---:|---|
| Uniform | 0/256 | 0% | 6.13 | dev |
| 60 | 0/256 | 0% | 16.43 | dev |
| 330 | 0/256 | 0% | 21.87 | dev |
| 1452 | 2/256 | 0.78% | 27.12 | dev |
| 5279 | 5/256 | 1.95% | 33.78 | dev |
| 10033 | 17/256 | 6.64% | 38.35 | dev |
| 14852 | 63/256 | 24.61% | 42.42 | dev |
| 14852 | 386/2048 | 18.85% | 40.94 | expanded |
| 16074 | 501/2048 | 24.46% | 41.55 | expanded |
| 15823 (boss branch) | 415/2048 | 20.26% | 41.11 | expanded |
| 19813 | 626/2048 | 30.57% | 42.28 | repeated A0 validation |
| 22273 (mixed candidate) | 711/2048 | 34.72% | 43.14 | repeated A0 validation |

Panels differ; avoid presenting the dev and expanded rates as identical comparable samples. Expanded panel has been reused for checkpoint evaluation, not final blind evidence.

The earlier 28,800 s v16074 continuation proposal is historical and superseded; do not launch it. See RUNBOOK.md.

## Current handoff (2026-12-31)
- Ordinary reference: v19813 (dispatch-8240691005), 30.57% A0. Pilot v19933 cleanly stopped after 600 s; explicit 80/10/10 effective sampling. Mixed candidate v22273 cleanly stopped after 12602.479 s with 9,855,788 decisions and 27,473 finished episodes (32 shutdown records excluded). Preserve all three checkpoints and freeze versioned copies.
- Paired repeated A0 v22273 vs v19813: +4.15 pp, 313 new wins, 228 lost wins, p=0.000296659, 2048 matched. A1: 102/256 vs 100/256; A2: 99/256 vs 91/256; combined 201/512 vs 191/512, p=0.43699. A1/A2 point estimates are promising, not statistically established gains.
- Best observed repeated-panel candidate is v22273, not a production promotion. More ordinary learning time could explain some or all gains; a controlled equal-budget A0-only vs mixed comparison from the same parent is needed for curriculum claims. No new training tonight; reconcile audit and provenance first. Next numeric curriculum milestone remains 50% A0; fresh holdout and promotion gates remain separate.
