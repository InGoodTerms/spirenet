# INFRA-004 — Resume/host compatibility and provenance
Status: backlog (high; before curriculum or migration)
Goal: fail closed on mismatched checkpoint vocab/catalog, host and observation contract; support explicit migrations.
Reason: evalpanel.py:306–311 validates catalog only for explicit override; :626 omits expected_hashes; train.py:1526–1549 lacks explicit hash match in resume path.
Dependencies: SAFE-001, INFRA-001, DEC-016.
Acceptance: changed IDs or catalog with same shapes, wrong host/hash and incompatible flags rejected before mutable writes/eval; test supported explicit migration. Record source revision, game/dll, vocab/catalog, resolved flags/config, dependencies, checkpoint and panel hashes; never commit game assets.
