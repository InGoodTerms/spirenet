"""Trainer integration regressions; run with project's torch/pytest environment."""
import dataclasses
import json
from pathlib import Path

import pytest

from spire import train
from spire.evalpanel import ensure_eval_panel
from spire.panel_exclusions import registered_panel_seeds
from test_train import small_config


def test_required_panel_missing_before_run_directory(tmp_path, monkeypatch):
    panels = tmp_path / "panels"
    panels.mkdir()
    monkeypatch.setattr(train, "panel_seeds", lambda *, required=(): registered_panel_seeds(panels, required))
    cfg = small_config(tmp_path, "missing-panel", required_eval_panels=["required.json"])
    with pytest.raises(ValueError, match="required evaluation panels missing"):
        train.Supervisor(cfg)
    assert not cfg.run_dir.exists()


def test_registered_config_roundtrip(tmp_path):
    cfg = small_config(tmp_path, "panel-roundtrip", required_eval_panels=["required.json"])
    assert train.build(train.TrainConfig, train.config_dict(cfg)).required_eval_panels == ("required.json",)
    default = small_config(tmp_path, "default-panel")
    assert "required_eval_panels" not in train.config_dict(default)


def test_host_seed_refused_with_discovered_panel(tmp_path, monkeypatch):
    panels = tmp_path / "panels"
    panels.mkdir()
    (panels / "a.json").write_text(json.dumps({"seeds": ["000000000001"]}))
    monkeypatch.setattr(train, "panel_seeds", lambda *, required=(): registered_panel_seeds(panels, required))
    cfg = small_config(tmp_path, "host-seed")
    cfg = dataclasses.replace(cfg, episodes=dataclasses.replace(cfg.episodes, seeds="host"))
    with pytest.raises(ValueError, match="actor-controlled"):
        train.Supervisor(cfg)
    assert not cfg.run_dir.exists()


def test_external_periodic_panel_created_then_excluded(tmp_path):
    path = tmp_path / "panels" / "periodic.json"
    cfg = small_config(tmp_path, "periodic", eval={"enabled": True, "panel": str(path), "panel_seeds": 2})
    with pytest.raises(ValueError, match="cannot read"):
        train.eval_panel_seeds(cfg)
    panel = ensure_eval_panel(cfg)
    assert train.eval_panel_seeds(cfg) == frozenset(panel.seeds)
