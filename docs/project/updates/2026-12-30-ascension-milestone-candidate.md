# Ironclad 25% curriculum candidate (2026-12-30 Eastern)

The 256-episode real-host development result at v19813 was 85/256 (33.20%), mean floor 42.79. The previous expanded 2048-game result was 501/2048 (24.46%); different panel sizes/results are not a paired comparison. TRAIN-002 requires >=25% on 2048 completed real-host episodes and no infrastructure failures before the scheduled curriculum promotion. v19813 is the latest verified candidate, not proven stronger than every older checkpoint. Preserve source run dispatch-8240691005 and its full checkpoint/optimizer; no training was started by this patch.

Proposed curriculum pilot: 80% A0, 10% A1, 10% A2, Ironclad only. Clone the actual verified ordinary-PPO saved config into a **new** config/run name and replace only its episode weights (preserving its seed-source setting), e.g.:

```json
{
  "lineups": [["IRONCLAD", 1]],
  "ascensions": [[0, 8], [1, 1], [2, 1]],
  "lineup_ascensions": []
}
```

Do not edit the original sampling.json, checkpoint, optimizer, approved dispatcher profile or run directory. No PPO, architecture, exploration or observation flags change. Explicitly verify config, hashes and safe resume before any new run. The V3 remote worker deliberately pins the original training config and allowed code paths; it cannot deploy this training-code change or authorize this curriculum. Local installation/review and a deliberately bounded new authorization are needed; do not loosen worker allowlists or bypass validation. Preserve the existing V3 service and profile for ordinary A0 rollback.

Local acceptance:
1. In a separate clean test checkout with required dependencies, run from py: `python -B -m pytest -q tests/test_lineup_ascensions.py tests/test_train_features.py -k "lineup or sampling_weights"`. The two new regression cases must pass as must existing sampling behavior.
2. Complete TRAIN-002 on the named expanded A0 panel, with real host, exact observation flags and preserved checkpoint; resolve SAFE-001/INFRA-004/VAL-003 gates and production-flag leak test VAL-002 per DEC-016. The remote wrapper protects a narrow set of A0 runs, not arbitrary changed-config training.
3. Verify the restart and thermal sensor identity; recheck GPU and real host boot. Run a short, isolated A0/A1/A2 pilot with a new local authorization after testing. Verify effective_lineup_ascensions in sampling.active.json and natural started/finished episodes per ascension. Completion mix can differ from start mix due to duration/failure; inspect both and do not treat partial episodes as ordinary losses.
4. Only after ready, run the requested 10,800-second continuation under a bounded thermal watchdog from the best eligible checkpoint. Evaluate A0 retention on the same fixed panel and A1/A2 separately. Keep the original A0 profile unchanged and do not promote automatically.

Cloud test limits: numpy available; Torch, pytest, real game and ROCm not available. Extracted actual sampler and SamplingWeights definitions ran without the full trainer imports; two deterministic 10,000-draw samples, old-regression reproduction, rejection and explicit-clear tests passed. Python syntax and diff checks passed. No live training, hardware or real-host curriculum test performed.
