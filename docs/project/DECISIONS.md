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

## DEC-015 — Parallel research screening
Status: Active
Use independent agents and external CPU environments for
research and preliminary tests before committing local GPU
resources. Major experimental policy changes begin at
50% independently validated Ironclad A10.

## Post-audit decisions — 2026-12-30
| ID | Status | Decision / rationale |
|---|---|---|
| DEC-016 | Active | Finish current ordinary PPO unchanged; require checkpoint/resume safety, compatibility checks, explicit real evaluation and verified ascension sampling before curriculum promotion. The current model is preserved. |
| DEC-017 | Active | Run production-flag hidden-information and independent game parity validation; passing internal replay and baseline leak tests alone does not establish full fidelity. |
| DEC-018 | Active | Basic throughput profiling is allowed between sessions now, independent of the 50% A10 research gate. Promote isolated changes only with repeated measured improvement and no material regression; do not change the live trainer. |
| DEC-019 | Active | Dashboard remains read-only; cache historical input and incrementally tail current metrics. Card analytics remains evaluation-only, opt-in and gated on performance; no extra games for dashboard refresh. |

## Remote operations — 2026-12-30 (reconciled from infrastructure branch)
| ID | Status | Decision / rationale |
|---|---|---|
| DEC-021 | Active except historical 8 h request superseded by DEC-023 | Owner requests reconnect at PC boot and one 8 h continuation. Keep scoped user service, no unrestricted shell or automatic interrupted-job resume. Require both short pilots and real evaluation before 8 h; preserve checkpoints and exact STOP scope. Verify pre-login lingering locally; no reboot mid-run. |
| DEC-022 | Active, refined by DEC-025 | Add independent daily Training Validation Agent with weekly research screening. Retain existing audit/update/dashboard agents. Agents report evidence; project manager controls authorized queue. No independent GPU jobs or changes to live training. |

DEC-020 is reserved because it was referenced by an earlier infrastructure ticket but its decision text was not located; do not reuse the ID.

## DEC-023 — Bounded curriculum research exception (2026-12-31)
Status: Active for the completed, explicitly owner-authorized isolated experiment only. Tyler opted for the 10-minute pilot and 3.5-hour 80/10/10 curriculum experiment while observation audit remained open, preserving v19813 and optimizer. v22273 is a provisional highest-performing dev-panel candidate; no automatic promotion, production merge, general weakening of DEC-016/017, or permission for another run. Future experiments and promotion remain subject to gate review; record separate approvals and actual evidence.

## DEC-024 — Public gameplay history and owner review (2026-12-31)
Status: Active. Tyler ruled Skittish activation a publicly observable combat mechanic, not cheating, and requested that ambiguous mechanics flagged by audits be explained to him before classification. Preserve existing production model/encoder behavior; no Skittish fix requested. Record test-harness candidate as unapplied, not an approved edit. Audit genuine hidden information independently and keep remaining VAL-002/VAL-001/VAL-004 evidence gaps open. Do not classify a private representation of a public fact as a leak merely because it is internal.

## DEC-025 — Operator self-service and agent focus (2026-12-31)
Status: Active. Provide paste-ready Konsole/fish commands and maintain a user-facing experiment reference. Five scheduled roles remain enabled: Project Audit, Training Validation, RL Research, Infrastructure & Dashboard (expanded from dashboard research), and SpireNet Update. Retain distinct responsibilities and existing cadence; no autonomous GPU jobs or deployment. Superseded remote eight-hour pilot task remains disabled and archived. Review branch only; no production changes.
