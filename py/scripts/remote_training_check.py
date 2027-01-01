#!/usr/bin/env python3
"""Local CPU compatibility check and real-host evaluation for an approved dispatch profile."""
import argparse
import dataclasses
import json
import os
from pathlib import Path
import sys

EXPECTED_GAME = "2472b7255d586efbb6c5cf5bc04aa56c8a90cb9bdf783b8bff0485d92beda2ec"


def check(root, config, checkpoint):
    sys.path.insert(0, str(root / "py"))
    import torch
    from spire.train import load_config, load_vocab, checkpoint_extra, build_net
    from spire.tokenize import Tokenizer
    from spire.host import real_host_spec
    from spire.learner import _normalise
    cfg = load_config(config)
    if not cfg.hosts.real or cfg.hosts.command or cfg.hosts.extra_args:
        raise ValueError("requires real host with no extra args")
    if cfg.vocab != "host" or cfg.catalog != "host":
        raise ValueError("requires host-pinned vocabulary and catalog")
    if cfg.practice.enabled or cfg.constructed.enabled or cfg.hard_case.on or cfg.eval.enabled:
        raise ValueError("only normal PPO with built-in evaluation disabled")
    if cfg.actor.actors * cfg.hosts.envs_per_actor > 32:
        raise ValueError("host count exceeds local profile limit")
    if cfg.learner.device != "cuda:0" or cfg.actor.device != "cuda:0" or cfg.learner.replica_device or cfg.actor.devices:
        raise ValueError("requires one approved ROCm device")
    spec = real_host_spec(cfg.hosts.real_config or None)
    host_dir = root / "host/out/bin/SpireHost/release"
    commands = (("dotnet", str(host_dir / "SpireHost.dll"), "--serve"),
                (str(host_dir / "SpireHost"), "--serve"))
    if spec.command not in commands:
        raise ValueError("unapproved real-host command")
    if spec.vocab.resolve() != (host_dir / "vocab/vocab.json").resolve() or spec.catalog.resolve() != (host_dir / "vocab/catalog.json").resolve():
        raise ValueError("unexpected vocabulary/catalog paths")
    if spec.env is None or Path(spec.env.get("SPIREHOST_GAME_DIR", "")).resolve() != (root / "host/game").resolve():
        raise ValueError("unexpected game directory")
    vocab, catalog = load_vocab(cfg)
    if catalog is None:
        raise ValueError("catalog required")
    ck = torch.load(checkpoint, map_location="cpu", weights_only=True)
    required = {"format", "config", "model", "ema", "optimizer", "counters", "ret_moments", "rng", "extra"}
    if ck.get("format") != 1 or not required <= ck.keys():
        raise ValueError("checkpoint does not contain full learner state")
    ex = checkpoint_extra(cfg, vocab, catalog)
    for k in ("vocab_hash", "catalog_hash", "model_config", "tokenizer", "actor_reset_flags"):
        if _normalise(ck["extra"].get(k)) != _normalise(ex.get(k)):
            raise ValueError("checkpoint compatibility mismatch: " + k)
    ppo = dataclasses.replace(cfg.ppo, micro_tokens=cfg.learner.micro_tokens) if cfg.learner.micro_tokens else cfg.ppo
    if _normalise(ck["config"]) != _normalise(ppo.to_dict()):
        raise ValueError("checkpoint PPO config differs")
    for k in ("version", "updates", "samples_seen"):
        if type(ck["counters"][k]) is not int or ck["counters"][k] <= 0:
            raise ValueError("checkpoint counters invalid")
    if not ck["optimizer"].get("param_groups") or not ck["optimizer"].get("state"):
        raise ValueError("optimizer state missing")
    tok = Tokenizer(vocab, cfg.tokenizer)
    net = build_net(cfg, tok, catalog)
    net.load_state_dict(ck["model"], strict=True)
    net.load_state_dict(ck["ema"], strict=True)
    return cfg, spec, vocab, catalog, ck, net, tok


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
    a = ap.parse_args()
    os.environ.pop("SPIRE_REAL_HOST_CONFIG", None)
    cfg, spec, vocab, catalog, ck, net, tok = check(a.root, a.config, a.checkpoint)
    summary = {k: ck["counters"][k] for k in ("version", "updates", "samples_seen")}
    summary.update(vocab_hash=vocab.hash, catalog_hash=catalog.hash)
    if a.mode == "eval":
        import torch
        from spire.actor import TorchPolicy
        from spire.evalpanel import evaluate, load_panel
        from spire.train import make_hosts
        from spire.schema import ResetFlag
        if not a.panel or not a.tag:
            raise ValueError("fixed approved panel and unique tag required")
        panel = load_panel(a.panel)
        net.to(torch.device("cuda:0")).eval()
        policy = TorchPolicy(net, tok, mode="greedy", version=summary["version"])
        flags = ck["extra"].get("actor_reset_flags")
        if flags is not None:
            flags = int(flags) & ~int(ResetFlag.HIDDEN)
        hosts = make_hosts(cfg.hosts, 8, seed=0, log_dir=a.result.parent / "eval-logs",
                           name=a.tag, expected_hashes=(vocab.hash, catalog.hash))
        try:
            result, _ = evaluate(panel, policy, tok, hosts, tag=a.tag,
                                 policy_info={"kind": "checkpoint", "version": summary["version"],
                                              "weights": "ema", "mode": "greedy"},
                                 hosts_info="real checked host", out_dir=a.result.parent / "eval-results", round_budget_s=600,
                                 reset_flags=flags, stop=lambda: a.stop_file is not None and a.stop_file.exists())
        finally:
            for h in hosts:
                h.close()
        summary.update(expected=result.expected_episodes, completed=result.completed_episodes,
                       partial=result.partial, summary=result.summary)
    with a.result.open("x", encoding="utf-8") as f:
        json.dump(summary, f)


if __name__ == "__main__":
    main()
