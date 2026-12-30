# EXP-001 — Ordinary PPO versus Act 3 boss practice
Status: completed; boss approach shelved. Date: Dec 29, 2026 Eastern. Game v0.115.0. Shared baseline v14852, seed 4243, 6600 s each, normal control vs boss practice target 25% (observed 17.6% child decisions). Separate run dirs tyler-ironclad-ab-{plain,boss}-20261229-195930. Configs in py/configs/runs/ab-{plain,boss}-20261229-195930.json; verify local files before reproduction.

Hypothesis: realistic boss state forking improves full-game A0 win rate per wall hour. Both evaluated greedy EMA on 2048 identical expanded-panel seeds.

| Metric | Baseline | Plain | Boss |
|---|---:|---:|---:|
| Version | 14852 | 16074 | 15823 |
| Wins | 386 | 501 | 415 |
| Win rate | 18.85% | 24.46% | 20.26% |
| Mean floor | 40.94 | 41.55 | 41.11 |
| New updates | — | 1222 | 971 |
| New decisions | — | 5,146,220 | 4,076,701 |
| Decisions/s | — | 779.5 | 617.5 |

Paired results: both win 238; plain only 263; boss only 177; both lose 1370. Plain advantage 4.20 percentage points (approx paired 95% CI 2.20–6.20 pp; exact McNemar p=0.0000482), conditional on these two frozen policies and seeds. No independent training replicas. Final boss conditional win: plain 501/1271 (39.42%), boss 415/1214 (34.18%); differences in entry state confound direct fight comparisons.

Both finished cleanly, no evaluation failures. Boss fork integrity gates passed; no fork failures/lost in A/B. Normal processed ~26% more decisions per wall time. Decision DEC-008: promote v16074, pause longer boss comparison, keep both checkpoints and code. Do not generalize this to all targeted-practice techniques or learning stages.
