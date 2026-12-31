# Working on Tyler's SpireNet fork

## Start here
Read [status](docs/project/STATUS.md), [roadmap](docs/project/ROADMAP.md), [decisions](docs/project/DECISIONS.md), and the active ticket. Read the relevant domain document before changes. Upstream documentation remains in docs/TRAINING.md and host/README.md. User instructions take precedence; verify the actual checkout and local configuration, not just this snapshot.

## Workflow
1. Check branch, working tree, active training processes and ticket. Do not disrupt running training.
2. State goal, reason, scope, acceptance criteria and test plan before substantial changes. For a major design, seek separate technical and requirements reviews when the user authorizes delegation.
3. Make focused changes; prefer a separate branch/worktree for research. Never switch or alter the running training checkout without permission.
4. Run meaningful tests; record actual results and any unverified claims. Do not weaken invariants or change expected results solely to pass tests.
5. Update status, decisions if changed, ticket and experiment record. Stage explicit paths, inspect staged diff, then commit with a clear message. Do not push without user authorization.

## Project manager gate review
- Before proposing, launching, resuming, or promoting a training run, reconcile the latest verified checkpoint/evaluation evidence with STATUS, ROADMAP, DECISIONS and ticket dependencies. Explicitly surface any reached or approaching milestone and list unmet gates; do not wait for Tyler to remind us.
- At milestones, material plan changes, audit findings, or changes to training/evaluation code, obtain an independent auditor review and a training-validation or research review as relevant. Compare their recommendations against the evidence and document accepted/rejected findings and reasons before implementation or launch.
- Treat a short development evaluation, CPU fixture, local unit test, and real-host full-panel validation as separate evidence. Do not mark a gate complete or silently revise a threshold because a smaller test passed. Propose changes with tradeoffs and obtain Tyler's approval for material departures from the roadmap.
- Throughout an ongoing experiment, use read-only research/review work in parallel when useful, without starting competing GPU jobs. Give Tyler a concise current gate checklist and next action before reboot or training. Preserve checkpoint/optimizer and record actual results.

- When an observation audit flags a potentially hidden game mechanic, explain the mechanic and exact accessed value to Tyler in gameplay terms and ask for his ruling before classifying an ambiguous finding or recommending a behavior change. Public combat history is legitimate even when represented internally; Skittish's observed once-per-turn activation is owner-classified public history. Do not change the production encoder/model or silently waive related audit coverage; record the ruling, evidence, and separate any proposed test-harness adjustment for explicit review.
- Provide copy-paste-ready Konsole commands (fish unless explicitly marked bash), including the correct working directory, real/fake distinction, paths, expected output, how to stop/verify, and safety implications whenever Tyler asks for an operational or experimental procedure. Keep the user self-service runbook current; never imply a command has been run when it has only been supplied.

## Invariants
- Preserve real-game/public-observation fidelity. No hidden draw order, future RNG, unrevealed choices or seed as a policy input. Search/training counterfactuals must use legal observations and appropriately resampled hidden futures.
- Protect original checkpoints and optimizer state; new experiments use distinct run directories. Never overwrite the sole known good checkpoint.
- Compare full-game natural-start performance, sample efficiency and wall-time efficiency; preserve unsuccessful results. Avoid cherry-picking; use paired seeds for comparisons, training replicas for algorithm claims, and fresh holdouts for final claims.
- No game DLLs/PCKs, generated catalog/localization, checkpoint files, bulky logs, credentials, or derived proprietary assets in Git. Preserve upstream MIT notice. Review staged files explicitly.
- Keep AMD ROCm compatibility and use fish-compatible shell commands (or explicit bash for heredocs). Prefer minimal, reversible changes; no architectural changes without evidence and approval.
- Report missing tests, unavailable data and uncertainty. Never claim an action ran on Tyler's computer based only on suggesting a command.
- Record a recurring mistake as a concise rule only if it prevents a concrete repeat; avoid duplicate rules.
