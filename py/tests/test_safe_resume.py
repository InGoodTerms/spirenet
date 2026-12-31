"""No invalid resume or second supervisor may mutate a run's existing artifacts."""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
import torch

from spire.learner import Learner
from spire.tokenize import Tokenizer
from spire.train import Supervisor, build_net, checkpoint_extra, load_vocab

from test_train import small_config


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def checkpoint(cfg):
    vocab, catalog = load_vocab(cfg)
    tok = Tokenizer(vocab, cfg.tokenizer)
    learner = Learner(build_net(cfg, tok, catalog), tok, cfg.ppo, device="cpu")
    # Non-empty valid Adam state so a malformed moment can be exercised.
    for param in learner.model.parameters():
        param.grad = torch.ones_like(param)
    learner.opt.step()
    learner.opt.zero_grad()
    learner.version = learner.updates = learner.ema_steps = 1
    src = cfg.run_dir / "ckpt" / "latest.pt"
    learner.save(src, extra=checkpoint_extra(cfg, vocab, catalog))
    return src


def sentinels(root: Path) -> None:
    for rel in ("metrics.jsonl", "episodes.jsonl", "train_state.json", "STOP", "weights/LATEST",
                "weights/acting-000010.pt", "config.json", "FAILED.json"):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}" if p.suffix == ".json" else "sentinel")


def close(supervisor: Supervisor) -> None:
    for writer in (supervisor.metrics, supervisor.agg.episodes, supervisor.agg.errors):
        writer.close()
    supervisor._release_run_lock()


def test_missing_resume_never_creates_run_directory(tmp_path: Path) -> None:
    cfg = small_config(tmp_path, "missing")
    with pytest.raises(FileNotFoundError, match="existing regular checkpoint"):
        Supervisor(cfg, resume=True)
    assert not cfg.run_dir.exists()


def test_explicit_resume_from_without_resume_refused(tmp_path: Path) -> None:
    cfg = small_config(tmp_path, "wrong-flag", resume_from=str(tmp_path / "missing.pt"))
    with pytest.raises(ValueError, match="require --resume"):
        Supervisor(cfg)
    assert not cfg.run_dir.exists()


@pytest.mark.parametrize("corruption", ["corrupt_bytes", "missing_ema", "counter", "vocab_hash",
                                         "catalog_hash", "model_config", "tokenizer", "actor_reset_flags",
                                         "shape", "dtype", "nan", "optimizer", "ppo", "rng"])
def test_invalid_checkpoint_preserves_existing_run(tmp_path: Path, corruption: str) -> None:
    cfg = small_config(tmp_path, corruption)
    src = checkpoint(cfg)
    sentinels(cfg.run_dir)
    if corruption == "corrupt_bytes":
        src.write_bytes(b"not a checkpoint")
    else:
        ck = torch.load(src, map_location="cpu", weights_only=True)
        if corruption == "missing_ema":
            del ck["ema"]
        elif corruption == "counter":
            ck["counters"]["updates"] = -1
        elif corruption in ("vocab_hash", "catalog_hash", "actor_reset_flags"):
            ck["extra"][corruption] ^= 1
        elif corruption == "model_config":
            ck["extra"]["model_config"]["n_heads"] = 1
        elif corruption == "tokenizer":
            ck["extra"]["tokenizer"]["pool_children"] = False
        elif corruption in ("shape", "dtype", "nan"):
            name = next(iter(ck["model"]))
            before = ck["model"][name]
            ck["model"][name] = (torch.zeros(1) if corruption == "shape" else
                                 before.to(torch.float64) if corruption == "dtype" else
                                 torch.full_like(before, float("nan")))
        elif corruption == "optimizer":
            ck["optimizer"]["state"][next(iter(ck["optimizer"]["state"]))]["exp_avg"] = torch.zeros(1)
        elif corruption == "ppo":
            ck["config"]["lr"] *= 2
        else:
            ck["rng"]["torch"] = torch.zeros(1, dtype=torch.uint8)
        torch.save(ck, src)
    before = snapshot(cfg.run_dir)
    with pytest.raises(Exception):
        Supervisor(cfg, resume=True)
    assert snapshot(cfg.run_dir) == before


def test_existing_fresh_or_external_branch_preserves_destination(tmp_path: Path) -> None:
    source = small_config(tmp_path, "source")
    path = checkpoint(source)
    cfg = small_config(tmp_path, "branch", resume_from=str(path))
    sentinels(cfg.run_dir)
    before = snapshot(cfg.run_dir)
    with pytest.raises(FileExistsError, match="must be empty"):
        Supervisor(dataclasses.replace(cfg, resume_from=""))
    with pytest.raises(FileExistsError, match="must be empty"):
        Supervisor(cfg, resume=True)
    assert snapshot(cfg.run_dir) == before


def test_branch_valid_checkpoint_preserves_source_and_exclusive_destination(tmp_path: Path) -> None:
    source = small_config(tmp_path, "source")
    path = checkpoint(source)
    cfg = small_config(tmp_path, "branch", resume_from=str(path))
    before = snapshot(source.run_dir)
    sup = Supervisor(cfg, resume=True)
    try:
        assert snapshot(source.run_dir) == before
        assert (cfg.run_dir / "config.json").is_file()
        # A legitimate same-directory resume has its own latest checkpoint.
        branch_ckpt = cfg.run_dir / "ckpt" / "latest.pt"
        branch_ckpt.parent.mkdir(parents=True)
        branch_ckpt.write_bytes(path.read_bytes())
        same = dataclasses.replace(cfg, resume_from="")
        output = snapshot(cfg.run_dir)
        with pytest.raises(RuntimeError, match="holds the run lock"):
            Supervisor(same, resume=True)
        assert snapshot(cfg.run_dir) == output
    finally:
        close(sup)
    second = Supervisor(same, resume=True)
    close(second)


def test_ordinary_resume_no_metadata_optout(tmp_path: Path) -> None:
    cfg = small_config(tmp_path, "legacy")
    src = checkpoint(cfg)
    ck = torch.load(src, map_location="cpu", weights_only=True)
    del ck["extra"]["actor_reset_flags"]
    torch.save(ck, src)
    before = snapshot(cfg.run_dir)
    with pytest.raises(ValueError, match="actor_reset_flags"):
        Supervisor(cfg, resume=True)
    assert snapshot(cfg.run_dir) == before
