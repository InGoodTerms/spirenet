# Architecture
Conceptual map of current system (inspect actual code before edits):

```
original game assembly (licensed local install)
     -> SpireHost driver / public observation encoder
     -> binary protocol + Python host clients
     -> tokenizer -> entity transformer -> masked legal action scores
     -> actor selects action -> host advances game
     -> rollout buffer -> PPO learner -> checkpoint / EMA policy
     -> dashboard and seed-panel evaluator
```

- host/: C# headless host, game assembly pinning, patches, observation schema and tests. host/game is locally generated and ignored; catalog is locally derived.
- py/spire/: Python actors, tokenizer, model, learner, PPO, checkpoint and eval code. Entry points include spire.train, spire.evalpanel and spire.dashboard.
- py/configs/: host settings and run configs.
- py/scripts/: tooling and smoke tests, migration scripts, experimental practice harness.
- eval/panels/: evaluation seeds; do not train on evaluation seeds.
- runs/: local checkpoints, logs and dashboards; never stage wholesale.

Policy uses entity features and legal-action masks, with value and auxiliary heads, trained via asynchronous PPO and GAE. EMA weights used in greedy evaluation. Our own 4M-class policy is distinct from published upstream weights.

### Research extension (not implemented)
At >=50% A10, prototype a skill manager plus gated skill-conditioned residual action scores. Existing policy must be behavior-preserving at initialization; test against frozen baseline. Later add learned option-level outcome models and possibly option composition. Do not assume full AgentOWL is a PPO drop-in.
