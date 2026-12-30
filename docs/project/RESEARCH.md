# Research backlog
Start with the existing algorithm until data shows a plateau. At independently confirmed 50% Ironclad A10, begin staged research; no change to current training.

## Primary
- RES-001: AgentOWL — Wasu Top Piriyakulkij et al., 2026, https://arxiv.org/abs/2602.02799. Learns hierarchical options and abstract option-outcome dynamics with hierarchical DQN. Proposed adaptation retains PPO, uses behavior-preserving initialization, a manager with option boundaries, skill-conditioned policy residuals, separate macro/micro credit and public-only features. Prototype options before adding a world model. Full AgentOWL is not an exact transplant.
- RES-002: BEACON — https://proceedings.mlr.press/v306/wang26jm.html (ICML 2026). Milestone-guided credit on language-agent trajectories; test separate local/global credit in full runs without replacing final objective.
- Evaluate separately; combine only after each improves baseline under fair budgets.

## Secondary hypotheses
- PPO stagnation / batch size and step size: https://rlj.org/papers/beukman2026preventing (RLC 2026). Larger collection windows and smaller policy changes may reduce noise; not equivalent to million-environment scaling.
- Recent-experience reuse: https://arxiv.org/abs/2610.01399. Retain recent transitions with importance weighting; watch policy lag, bias, memory and GPU cost.
- R2VPO: https://proceedings.mlr.press/v306/luo26h.html (ICML 2026). Ratio-variance regularization instead of hard PPO clipping; experimental in this game.
- VRPO: https://arxiv.org/abs/2605.19235. Action-value critic and variance reduction in imperfect-information self-play; single-player transfer unverified.
- SIPP: https://arxiv.org/abs/2603.27515. Self-imitation; related upstream experiments have mixed outcomes.
- Capacity growth to larger model: benchmark equal compute, not only equal updates. Upstream paper compared smaller continuation with expansion.
- Boss practice: shelved after our first A/B; see experiment record. Do not revisit without a new hypothesis.

## Reference baselines
- SpireNet paper: https://arxiv.org/abs/2612.14299 (reported 91.83% average A10 on six character dev panels, game v0.114.0; not our result).
- AlphaDefect: https://arxiv.org/abs/2611.31076 (boss practice and search research, prior reference).
- Failure-driven restarts: https://arxiv.org/abs/2611.12088 (mixed results across characters).

No papers above guarantee improved performance for our project; audit current source and full paper before implementation.

## Preliminary experiment policy
Prioritize research, implementation and correctness testing.
Use synthetic environments for inexpensive screening.
Do not treat synthetic gains as evidence of Slay the Spire gains.
Reserve substantial GPU training for promising candidates.
