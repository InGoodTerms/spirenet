# STATS-001 — Card-level outcome statistics (evaluation only)

**Status:** Backlog — feasibility supported; implementation not yet approved.  
**Goal:** Show the checkpoint's best-performing deck cards, with sample counts and optional local artwork, without sacrificing training speed.  
**Reason:** Give Tyler actionable insight into what the trained policy uses successfully, and eventually support post-run analysis. Do not change the model, reward, action masks, actor or learner for this feature.

## Evidence from supplied source / logs

- `py/spire/metrics.py`: `ActionStats.add` / `merge_action_stats` aggregate counts by decision kind and action verb, not card identity. `EpisodeRecord` / `as_dict` contain outcome, seed, floor, versions and other episode counters, but no deck or picked/played card identities. Optional `removal` is a removal-rule counter, not a complete pick history.
- Scanned the supplied day-3, plain A/B, boss A/B and recent metrics. The only top-level card-named training counters were `card_offer_reopens` and `card_offer_reopen_share`. Neither identifies cards or links them to outcomes.
- Both A/B result JSONs contained 2,048 episodes, with no deck/pick/play fields. Existing data cannot retroactively produce credible per-card win rates.
- Supplied local host schema (`host/SpireHost.Obs/Schema/SchemaV1.cs`) contains a `CARDS` table and zones including deck and offer. Supplied `py/spire/hard_case.py` excerpt imports `Frame`, `CardCol`, `G`, `Table`, `Zone`, and defines constants for card ID, seat, zone and deck. This supports inspecting the policy's already-public observation data; no need to access hidden information or add C# engine hooks. The Python frame access API and terminal deck availability are not yet verified.

## Proposed design — no live training collection

1. During the next **scheduled, training-paused checkpoint evaluation**, opt in to record card information from the frames the evaluator already receives. Existing training/exploration and baseline evaluation remain unchanged unless this flag is explicitly enabled. Do not add hosts, additional live training rollouts, or continuous per-decision logs.
2. Start with **final observed deck presence**, using the terminal observation only if it contains the complete deck. Verify against ordinary deck rows; if terminal deck absent, use the latest verified full public deck observation and label it “last observed deck.” On losses and wins, use the same definition. If a trustworthy final deck cannot be extracted, defer this metric. Use a set of card identities, not repeated copies; retain optional copy count separately for future analysis. Combine upgrade variants only if the catalog confirms the base identity.
3. Store one compact record per successfully completed evaluation episode (checkpoint/version, game/vocab hashes, panel, seed ID, character, ascension, outcome, card-ID set). Failed/truncated runs are reported separately, not counted as ordinary finished wins/losses. This is a proposed sidecar schema, not an existing field in the repository. Validate every join using stable explicit keys, not file row order.
4. Aggregate the completed sidecar **offline** into a small card-stats JSON. Maintain separate cohorts by game/vocab version, character/ascension, policy checkpoint and panel/mode; do not mix old and new learned policies, practice children or stochastic and greedy evals. The dashboard reads only the completed atomic aggregate, no GPU/runtime inference. Update with each new planned evaluation; do not claim live card-level metrics.
5. Optional later expansion, only if confirmed inexpensive: at card-reward offers, record offered IDs and selected ID after verifying action references and offer semantics; deduplicate reopened offer screens, distinguish skip, shop/event acquisitions and unavailable actions. This supports pick rate and win rate conditional on choosing a card. Do not call card-play frequency a win-rate measure. Avoid extra inference/training or replay in normal operation.

## Statistics and display

- Deck presence: finished episodes with card / finished episodes in cohort; wins / finished episodes with card; include wins, losses, total appearances and Wilson 95% interval. Count each episode at most once per card.
- Card choice (later): picks / eligible offers (unique reward opportunities); win rate among episodes picking the card; deduplicate episode IDs for the latter. A card's offered-but-not-picked comparison may help, but still has selection bias. Show stage/floor at acquisition when available rather than combining early and late picks.
- Show raw observed percentage with uncertainty, rank by conservative Wilson lower bound. Start with **at least 50 completed episodes per card** for a visible rank; prefer **100+** for top-card callouts. Below 50 show “insufficient data,” counts, not a rank. At n=100, 50% win rate has roughly ±10 percentage-point 95% uncertainty, so do not present small ranking differences as significant. Show totals for the panel and cohort baseline alongside card results.
- Strong decks survive long enough to pick additional cards; rare cards, events, synergies, offered alternatives, and policy choices are confounders. Label explicitly **associated win rate, not causal card power**. Starter cards or omnipresent cards are baseline-like and may be excluded from the top-card leaderboard with a visible filter.
- Card tiles use names resolved from matching local vocabulary/catalog. Optional user-provided or authorized local card artwork keyed by the matching stable card ID; text-only name/rarity tile if unavailable. Do not fetch external protected game art, reconstruct it, bundle game assets, or scan game install assets indiscriminately. Image rendering should be local, cached/lazy and not required for the feature. Artwork is a separate opt-in after the statistic passes the benchmark.

## Source inspection required before coding

Request a small source-only bundle from the local fork (no game DLLs/PCK/assets or checkpoints):

- `py/spire/evalpanel.py` — `evaluate`, `load_policy_net`, and CLI eval path; locate episode step/terminal loop or its delegate.
- `py/spire/actor.py` — find where `EpisodeRecord` is constructed and where frame/action references are available; **inspect only**, avoid modifying training hot path.
- `py/spire/proto.py`, `py/spire/schema.py` — actual Frame accessor/table methods, `CardCol.CARD_ID`, `CardCol.ZONE`, `CardCol.SEAT`, `Zone.DECK` / `Zone.OFFER`, frame/action references, terminal semantics.
- `py/spire/host.py` — confirm receive path and terminal frame ownership; no new host round trips.
- `py/spire/vocab.py` — `Vocab` / `Catalog` mapping of numeric IDs to stable names/base card identity and game/vocab metadata.
- `py/spire/hard_case.py` — inspect existing public-deck reader (the excerpt confirms relevant constants but not method name/implementation); reuse its established convention if appropriate.
- `py/spire/metrics.py` — `EpisodeRecord`, `FINISHED`, `TRUNCATIONS`, `wilson_interval` outcome semantics.
- `py/spire/dashboard_pro.py` — optional read-only card-stats aggregate input and local card tile rendering.

If evaluation delegates to shared actor functions, introduce a disabled-by-default evaluator-specific observer only if inspection confirms no meaningful training overhead; otherwise use a separate evaluation-only wrapper rather than touch training. Resolve actual code and test APIs before writing any patch.

## Performance and validation gate (before merging)

- Use an immutable known checkpoint with the same frozen panel, same seed IDs, same greedy/EMA weights, 16 evaluation environments, same hardware and game/vocab, training paused. Start with a small subset to establish correct deck reads on early losses and wins; then run the same 256–2,048-seed cohort in baseline and instrumented mode. Alternate order across at least three paired runs to reduce thermal/cache bias. If results are too noisy to detect a 2% effect, do not declare performance parity: repeat or keep feature off.
- Verify the same seed-by-seed terminal outcomes, floor, decisions, final HP and other available public terminal fields; compare per-decision signatures if an existing trace allows it, but do not add heavyweight trace logging solely for the benchmark. Validate no duplicates, proper failure handling, per-card counts <= completed episodes, all IDs resolvable or reported unknown, deterministic aggregate across orderings, and accurate ranking thresholds.
- Median instrumented evaluation wall time must remain within **2%** of baseline (measurement tolerance, not permission to knowingly slow training). Report raw paired timings, decisions/s, CPU/RAM and output bytes. If persistent slowdown, excessive storage, missing/inaccurate deck rows, state changes, seed discrepancies or ambiguity: reject the feature rather than affect training.
- A small aggregate may be displayed during training only after checking the same dashboard refresh cadence with and without the optional card panel while holding existing training settings constant. Compare steady-state decisions/s and learner updates/min using matched windows, excluding startup/checkpoint/evaluation pauses. If it measurably degrades throughput or resource headroom, keep the statistics as an offline report or scrap the live panel. User priority is training speed.
- To pause/abort: disable the evaluator option and/or omit the card-stats aggregate when opening the dashboard; no model rollback or training-config change is needed. Never automatically run additional evaluation jobs to refresh the card panel.

**Acceptance:** Evidence-backed, statistically labeled card rankings and optional local artwork, generated only as part of planned evaluation work, with no measurable degradation in training speed. If the performance gate is not met, do not enable the feature.
