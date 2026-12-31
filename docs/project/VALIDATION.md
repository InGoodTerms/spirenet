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

## 2026-12-31 evidence and unresolved gates
- Candidate CPU suite 182 passed, 14 skipped, 1 failed (locale-dependent stale-output expectation); not a wholly green suite. Production-flag baseline observation selftest 21/21 passed. Reported observation diagnostic RESET 795: 1,781 probes, 76,347 correct 20-table frames, zero abort/restore failures; does not by itself establish semantic parity.
- Skittish: owner-confirmed publicly observable activation on attack. Existing production behavior is approved; no correction requested. Unapplied diagnostic/test-harness candidate is not a production change or a closed observation gate. Explain ambiguous mechanics to the owner before classifying or changing them. Continue testing actual hidden state and independently verifying live-game parity.
- A0 repeated validation: v19813 626/2048; v22273 711/2048, 95% CI 32.69–36.81%, lower one-sided 33.01%; matched 2048, p=0.000296659. Older comparator metadata is legacy, not a strict attestation. A1/A2 strict real comparison matched 512, no unmatched, 201/512 vs 191/512, p=0.43699; no observed eval failures. Development panel only. No fresh sealed holdout or independent live parity established.
- Maintain exact checkpoint/host/build/catalog/vocab/reset/seed exclusions and comparison provenance; review SAFE-001, INFRA-004, VAL-003 and VAL-004 before production promotion. No autonomous extra GPU jobs.
