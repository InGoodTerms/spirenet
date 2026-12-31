#!/usr/bin/env python3
"""Private CPU compatibility and real validation for fixed mixed pilot."""
import argparse
import json
import os
from pathlib import Path

import remote_dispatch as v2
import remote_dispatch_v4 as d
import remote_training_check as old


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("check", "eval"))
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--checkpoint", type=Path, required=True)
    ap.add_argument("--result", type=Path, required=True)
    ap.add_argument("--panel", type=Path)
    ap.add_argument("--tag")
    ap.add_argument("--stop-file", type=Path)
    ap.add_argument("--long-check", action="store_true")
    a = ap.parse_args()
    os.environ.pop("SPIRE_REAL_HOST_CONFIG", None)
    if a.root != d.ROOT:
        raise ValueError("invalid mixed root")
    # Old CPU check verifies host paths, real host flags, architecture and full checkpoint.
    # New integrated preflight must additionally restore actual optimizer on CPU.
    before = v2.sha(a.checkpoint)
    cfg, spec, vocab, catalog, ck, net, tok = old.check(a.root, a.config, a.checkpoint)
    from spire.train import preflight_resume
    if tuple(cfg.required_eval_panels) != tuple(sorted(d.panel_manifest(a.root))):
        raise ValueError("incomplete registered exclusion scope")
    if cfg.episodes.seeds not in ("rng", "csprng") or cfg.learner.allow_ppo_config_change:
        raise ValueError("unsafe seed or PPO config override")
    if a.long_check and a.mode != "check":
        raise ValueError("long check cannot launch evaluation")
    d.config_allowed(d.read_json(a.config), d.panel_manifest(a.root), a.root, long_job=a.long_check)
    preflight_resume(cfg, a.checkpoint)
    flags = ck["extra"].get("actor_reset_flags")
    if flags != 795:
        raise ValueError("unexpected checkpoint RESET flags")
    summary = {k: ck["counters"][k] for k in ("version", "updates", "samples_seen")}
    summary.update(vocab_hash=vocab.hash, catalog_hash=catalog.hash, reset_flags=flags, checkpoint_sha=before)
    if a.mode == "eval":
        import torch
        from spire.actor import TorchPolicy
        from spire.evalpanel import evaluate, load_panel, validate_complete_result
        from spire.train import make_hosts
        if a.panel not in [a.root / "eval/panels" / name for name in d.PANEL_NAMES.values()] or not a.tag or not a.stop_file:
            raise ValueError("approved panel/tag/stop required")
        panel_sha = v2.sha(a.panel)
        panel = load_panel(a.panel)
        net.to(torch.device("cuda:0")).eval()
        policy = TorchPolicy(net, tok, mode="greedy", version=summary["version"])
        hosts = make_hosts(cfg.hosts, 16, seed=0, log_dir=a.result.parent / "eval-logs",
                           name=a.tag, expected_hashes=(vocab.hash, catalog.hash))
        try:
            result, path = evaluate(panel, policy, tok, hosts, tag=a.tag,
                                 policy_info={"kind": "checkpoint", "version": summary["version"],
                                              "weights": "ema", "mode": "greedy", "temperature": 0.0,
                                              "backend": "real", "vocab_hash": vocab.hash,
                                              "catalog_hash": catalog.hash, "reset_flags": flags,
                                              "mask_reward_relic_before_card": tok.config.mask_reward_relic_before_card,
                                              "checkpoint_sha256": before},
                                 hosts_info="real checked host", out_dir=a.result.parent / "eval-results",
                                 round_budget_s=1800, reset_flags=flags,
                                 stop=lambda: a.stop_file.exists())
        finally:
            for h in hosts:
                h.close()
        saved = d.read_json(path)
        eps = validate_complete_result(saved)  # raises on partial, errors, key/hash/summary mismatch
        keys = {(d.canon(e["seed"]), e["lineup"], e["ascension"]) for e in eps}
        wanted = {(s, lu, asc) for s in panel.seeds for lu in panel.lineups for asc in panel.ascensions}
        if keys != wanted or len(eps) != len(wanted):
            raise ValueError("actual frozen panel keys differ")
        policy_info = saved["policy"]
        fields = {"backend": "real", "mode": "greedy", "weights": "ema", "temperature": 0.0,
                  "vocab_hash": vocab.hash, "catalog_hash": catalog.hash, "reset_flags": flags,
                  "version": summary["version"], "checkpoint_sha256": before}
        if any(policy_info.get(k) != v for k,v in fields.items()):
            raise ValueError("evaluation policy metadata mismatch")
        if v2.sha(a.panel) != panel_sha or a.stop_file.exists():
            raise ValueError("evaluation panel modified or stopped")
        summary.update(expected=result.expected_episodes, completed=result.completed_episodes,
                       partial=result.partial, stop_reason=result.stop_reason, summary=result.summary,
                       panel_sha=panel_sha, strict_verified=True)
    if v2.sha(a.checkpoint) != before:
        raise ValueError("checkpoint mutated during operation")
    d.v3.private_json(a.result, summary)


if __name__ == "__main__":
    main()
