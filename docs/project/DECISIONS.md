# Decision log
Append immutable numbered entries; mark prior entries superseded by a newer ID when applicable. Do not silently rewrite why a decision was made. Dates below refer to initialization of this log, not necessarily original decision dates.

| ID | Status | Decision / rationale |
|---|---|---|
| DEC-001 | Active | Maintain an independent MIT-licensed fork to reduce dependency on upstream updates. |
| DEC-002 | Active | Train our own policy weights; upstream weights are reference benchmarks, not our training initialization. |
| DEC-003 | Active | Policy receives only human-visible information; simulator correctness and hidden-info checks are mandatory. |
| DEC-004 | Active | Prioritize the single RX 9070 XT and ROCm compatibility; benchmark wall time and resources. |
| DEC-005 | Active | Ironclad first, then assess transfer learning across characters. |
| DEC-006 | Active | Gradually introduce ascensions at validated A0 milestones 25/50/70/90%; distributions are adjustable. |
| DEC-007 | Superseded by DEC-008 | Explore boss-only/assisted practice using realistic forked late-game states. |
| DEC-008 | Active | Ordinary PPO is preferred for now: 24.46% vs 20.26% A0 after 110 min each. Preserve both branches; do not infer universal superiority from a single pair. |
| DEC-009 | Active | At 50% A10, investigate hierarchical options (AgentOWL) and milestone-guided credit assignment (BEACON), separately against control first. |
| DEC-010 | Active | Keep immutable baseline checkpoint and distinct output runs for experiments; equal-time and equal-sample metrics. |
| DEC-011 | Active | Aspirational 90%+ A10 per character, with independent evaluation. |
| DEC-012 | Active | Long-term goal: contextual stats and post-run coaching. No live-game UI clone or automatic play required. |
| DEC-013 | Active | Use Git-tracked project docs, tickets and session handoffs; keep upstream documentation intact. |
| DEC-014 | Proposed | Use isolated worktrees for substantial experiments and separate technical/requirements review when appropriate. |

New decision template: ID, date, status, problem, decision, alternatives, evidence, consequences, supersedes/superseded-by, owner approval (if applicable).
