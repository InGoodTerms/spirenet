# Morning technical review — 2026-12-31 Eastern

Status: review-only, no production code changes or GPU launch. Checkpoint and recorded seed verification in STATUS.md. Owner is running one real A0 baseline re-evaluation for missing legacy provenance; keep other GPU jobs idle.

## VAL-003 / INFRA-004 — validation hardening
Independent source review of integrated audit candidate found:
- Strict comparison checks real backend, expected key digest and vocab/catalog hash but does not reject differing RESET flags, weights, mode, temperature or effective reward/relic mask. These settings matched in the reported runs (mask not yet checked); the prospective guard is missing. Distinguish deliberate diagnostic ablations from like-for-like promotion comparisons. Record exact checkpoint identity, pinned host/game/build and actual frozen panel identity privately; do not retrofit missing legacy metadata.
- load_policy_net only checks actual catalog hash when catalog override supplied. Check loaded catalog unconditionally against checkpoint hash, including default path.
- Reusing an eval tag may append to old episode JSONL while replacing summary. Reject both pre-existing output files, reserve unique tags, and publish final summary atomically.
- Panel exclusions accept raw seeds and skip malformed inputs; pin a canonical combined registered panel manifest across checkouts, fail closed if required panels absent/malformed. Observed record scan is not full lineage proof.
- Add focused CPU regression cases for mismatched settings, catalog drift, duplicate tags, missing/malformed/aliased panels, exact panel keys and provenance. Preserve existing results as historical evidence. Independent sealed holdout and live parity remain open. Skittish owner-approved public-history mechanic; no production correction requested.

## INFRA-005 — locally authorized mixed-profile design
Current V3 enrolled A0 scope stays unchanged. No arbitrary shell, remotely supplied paths, curriculum weights or deployment. No auto-launch or resume after reboot. Proposed separate locally opted-in mixed profile with a fixed reviewed integrated source revision/worktree, preserved immutable v22273 full checkpoint (expected version and local hash), pinned host/spec and registered frozen panels, fixed Ironclad 80/10/10 with empty lineup overrides, unchanged PPO/optimizer. V3 remains recoverable; preserve replay DB and inflight markers. Never inherit A0 pilot success markers into new profile.
- Refactor profile-root scope for authorize/checks/prepare/finish/inspect; verify host game asset symlink target by local identity and hash. Reject dirty/unpinned source, traversal, arbitrary real_host/spec/extra flags, unapproved effective mix, migrations, wrong source version/hash. Pin local approved settings; stage exact reviewed commit first.
- Before launch, require no trainer/eval, no unresolved old or new inflight operations, private immutable profile, ample resources and preflight real host compatibility, actual optimizer restore, registered panels and seed exclusions.
- Per run unique directory and receipt; check sampling input/active output, fail closed on unauthorized edits, verify exact source hash and clean final checkpoint. Scope STOP to exact active run. On missing sensor, overheat, deadline/stop fault, watchdog stop and no promotion; do not clear unresolved marker or assume a guaranteed hard exit. Test fake process/sensor/clock cases before installation.
- Require new <=600 s duration and STOP pilots, then complete real eval with matching explicit metadata and expected frozen panel keys (A0 and A1/A2 separately). Longer training only after accepted fresh gates and Tyler's explicit duration authorization.
- Local install/enrollment requires explicit owner approval; no existing service changes in this review.

## Sequence
1. Finish current A0 baseline re-evaluation and strict paired comparison.
2. Stage separate reviewed validation/safety integration with CPU tests; verify locally and preserve existing checkpoint. Review actual host/code and remaining fidelity gates.
3. Implement and validate bounded local mixed profile; dashboard accurately distinguishes local/unmanaged and dispatcher-managed progress.
4. Owner-approved continuation toward 50% A0. No higher tier or new major algorithm yet.
