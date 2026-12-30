# Validation and evaluation rules
Game v0.115.0; game assembly SHA-256 2472b7255d586efbb6c5cf5bc04aa56c8a90cb9bdf783b8bff0485d92beda2ec; vocabulary version 5 hash 0x94372D40; catalog hash 0x8C041F96 (locally generated).

## Existing evidence (from terminal reports)
- Build and boot: success; 128 registered patches; 0 boot game errors.
- Driver, combat, rooms, events: passed.
- Observation selftest 21/21 passed after preview port; exact mismatch 0 in reported test.
- Ledger consistency passed; this does not establish semantic correctness of every patch.
- Determinism 96 normal + 24 forced-HP runs and replay selfchecks 48 normal + 12 forced-HP passed.
- Python real-host smoke: 24 episodes, 1,348 decisions, 0 problems/disagreements.
- Boss fork gate: 256 child episodes, first frames matched, reward/segment/action checks passed.
- Fidelity audit_site_table_complete remains failed; separate replay area selftest exit 2. Unpublished inputs suspected missing; do not mark these as passed.
- Actual independent live-game parity and full hidden-information audit still pending.

## Protocol
Evaluate greedy EMA on frozen panels; record score, mean floor, failures, config/reset flags, game version and checkpoint identity. Pair outcomes by seed, character and ascension. Record both wins rescued and wins lost. A/B seed intervals measure frozen policy differences, not training-seed reproducibility. Use independent training repetitions for method claims.

Panel names: tyler-ironclad-a0-v01150-dev (256), tyler-ironclad-a0-v01150-validation (2048). Audit exclusion from training and design fresh holdouts before high-ascension claims. Do not use evaluation seeds for hard-case sampling. Keep repeated validation and sealed final holdout distinct.

Live parity plan: verify same build, unlocks, character, ascension and seed; compare legal actions, observations, map generation and rewards along user-provided/authorized actual-game runs. Include hidden-state invariance tests, not just deterministic self-replay. Never claim independent parity from internal selfchecks alone.
