# Training
Verified best checkpoint: runs/tyler-ironclad-ab-plain-20261229-195930/ckpt/checkpoint-v16074.pt (named backup requested; verify exists). Original latest.pt in the same run directory is the source of the backup. Separate boss result v15823. Both derive from v14852.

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

Panels differ; avoid presenting the dev and expanded rates as identical comparable samples. Expanded panel has been reused for checkpoint evaluation, not final blind evidence.

Current planned continuation uses ab-plain-20261229-195930.json as parent config, new run name tyler-ironclad-main-v16074, 28,800 s, seed 4244, practice actors 0. Verify terminal, metrics and checkpoint. See RUNBOOK.md.
