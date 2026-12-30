# GitHub development workflow

## Scope
GitHub is the source of truth for committed source, project decisions, tickets and compact evidence. Tyler's desktop remains the real-game and ROCm execution environment. Scheduled agents can inspect only authorized accessible data; they do not control the desktop or automatically communicate with each other.

## Branches
- `main`: upstream baseline; do not develop or deploy from it.
- `port/v0.115.0`: current stable training branch. Keep unchanged during active sessions. A future game-version port gets its own stable branch.
- `dev`: integration branch based on the current stable branch.
- `feature/<ticket>-<description>`: focused development branch off dev.
- `experiment/<id>-<description>`: isolated experiment, with a preserved baseline and distinct local run directory.

Use pull requests from feature to dev. Review the diff, relevant tests and ticket acceptance; no force pushes. Promote dev to the stable branch only after the applicable local compatibility/fidelity/safety gates and at a deliberate between-session deployment. Do not change main or upstream.

## Authority
Tyler authorizes the project manager to implement necessary bug fixes, dashboard, documentation, test and behavior-preserving performance/compatibility improvements. Technical changes still require evidence and review. Major architecture, reward/objective or curriculum changes outside the agreed roadmap, interrupting training, deleting checkpoints and resetting training require explicit owner approval. Specialist agents remain read-only; report recommendations and evidence to the manager. Never assume a scheduled task can see uncommitted local edits.

## Pull request checklist
- Ticket ID, rationale, scope and non-goals; linked active decision(s).
- Tests run and actual outcomes, including limitations; separate synthetic CPU results from real-game/ROCm validation.
- Verify no model-policy hidden-information regressions, no checkpoint overwrite, and no sensitive or proprietary files.
- For runtime changes, assess performance and existing checkpoint compatibility; isolate and measure between sessions.
- Preserve MIT license. Do not post keys, absolute personal paths, raw runs, game assemblies, generated catalog/localization, model weights, logs or unauthorized game assets.
- Keep docs/tickets consistent. Request independent review for substantial changes. No silent merge of failing or unavailable required gates.

## CPU CI
Initial smoke scope: Python AST/compile sanity and existing synthetic protocol/schema/vocabulary tests. No game DLL, game-derived catalog, GPU, or real host required. GitHub Actions may be disabled on a fork or need additional authorization; confirm actual workflow results before counting CI as validated. Add narrowly scoped training safety/sampler tests as they are implemented. The real-game and ROCm gates remain local.

## Safe sync
On the desktop while training runs, `git fetch origin` is safe for the checked-out files; do not checkout, pull, merge, reset or build the live trainer. After the run completes and its checkpoint is preserved, inspect `git status --short` and `git diff`. Selectively commit reviewed source/config/doc changes, never use `git add .` blindly. Reconcile local changes before pulling. When the current stable branch is clean and an approved promotion exists, `git pull --ff-only` avoids implicit merges. Do not use force/reset/stash automatically.

Local Dashboard Pro, its tests and current run configs may be newer than GitHub; inspect and sync selectively after training. Preserve local artifacts and checkpoint history. Do not overwrite dashboard code based on stale remote content.

## Agent reporting
Daily audit 00:05 Eastern; game/upstream update watch around 00:27 Eastern; dashboard research around 08:00 Eastern. They report new findings in the project conversation; audit reports issues when found during its scheduled checks, not continuously. The manager triages findings into tickets and owns implementation. A repository connection alone does not establish scheduled-run access; verify on first run.
