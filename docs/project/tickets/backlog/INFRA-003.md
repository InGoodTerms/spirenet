# INFRA-003 — Parallel research infrastructure

Status: backlog

## Goal
Prepare independent research and preliminary testing
without consuming the primary training GPU budget.

## Acceptance criteria
- Isolated experimental branches or worktrees.
- CPU-based correctness and synthetic benchmarks.
- Independent technical and requirements reviews.
- Clearly separate preliminary results from real-game results.
- Begin major model experiments at validated 50% A10.
- Preserve the baseline training lineage.

## 2026-12-30 implementation progress
- GitHub read/write connection verified against Tyler's fork; dev and feature branches created from stable.
- Development/deployment workflow and initial CPU smoke workflow proposed for review; see [development workflow](../../DEVELOPMENT.md).
- CI acceptance requires an actual successful run, not merely a workflow file. CPU-only tests cannot validate real-host game fidelity or ROCm behavior.
- Remaining: verify scheduled-agent repository access, selectively sync local source/configs, expand CPU safety tests, independent review on substantial changes, and record successful promotion. Keep ticket open until evidence exists.
