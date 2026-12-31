"""VAL-003: strict panel identity, explicit backends, real frame hashes, failure-free comparisons."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from spire import evalpanel as ep
from spire.schema import ResetFlag


def _rows():
    return [
        {"seed": "000000000001", "lineup": "IRONCLAD", "ascension": 0, "result": "win", "floor": 51},
        {"seed": "000000000002", "lineup": "IRONCLAD", "ascension": 0, "result": "loss", "floor": 12},
    ]


def _result(backend="real"):
    rows = _rows()
    return {
        "panel": "synthetic-test", "policy": {"backend": backend, "vocab_hash": 11, "catalog_hash": 22,
            "kind": "checkpoint", "weights": "ema", "mode": "greedy", "temperature": 0.0, "reset_flags": 3,
            "mask_reward_relic_before_card": False, "max_episode_decisions": 0},
        "episodes": rows, "expected_episodes": 2, "completed_episodes": 2, "partial": False,
        "stop_reason": "complete", "summary": ep.summarize(rows),
        "expected_key_sha256": ep._key_digest(ep._pair_key(r) for r in rows),
    }


@pytest.mark.parametrize("mutate,match", [
    (lambda x: x["episodes"].append(deepcopy(x["episodes"][0])), "counts"),
    (lambda x: x["episodes"][1].update(seed="OOOOOOOOOOOI"), "duplicate"),
    (lambda x: x["episodes"][1].update(seed="000000000003"), "expected key"),
    (lambda x: x["episodes"][1].update(result="error"), "failed episode"),
    (lambda x: x["episodes"][1].update(result="decision_cap"), "failed episode"),
    (lambda x: x["episodes"][1].update(ascension=1.5), "ascension"),
    (lambda x: x.update(partial=True), "incomplete"),
    (lambda x: x.update(stop_reason="shutdown"), "incomplete"),
    (lambda x: x.update(completed_episodes=1), "counts"),
    (lambda x: x["policy"].pop("backend"), "backend"),
    (lambda x: x["policy"].update(catalog_hash=0), "frame hashes"),
    (lambda x: x["policy"].pop("reset_flags"), "RESET flag"),
    (lambda x: x.pop("expected_key_sha256"), "metadata"),
    (lambda x: x["summary"]["all"].update(wins=2), "summary"),
])
def test_strict_complete_result_rejects_ineligible(mutate, match):
    result = _result()
    mutate(result)
    with pytest.raises(ValueError, match=match):
        ep.validate_complete_result(result)


def test_pairing_does_not_silently_intersect_or_count_errors():
    a, b = _rows(), _rows()
    assert ep.paired_compare(a, list(reversed(b)))["all"]["pairs"] == 2
    with pytest.raises(ValueError, match="key sets"):
        ep.paired_compare(a, b[:1])
    with pytest.raises(ValueError, match="duplicate"):
        ep.paired_compare(a, b + [b[0]])
    b[0]["result"] = "lost"
    with pytest.raises(ValueError, match="failed episode"):
        ep.paired_compare(a, b)


def test_complete_pair_requires_same_backend_panel_and_real_hashes():
    a, b = _result(), _result()
    b["episodes"].reverse()
    assert ep.compare_results(a, b)["all"]["pairs"] == 2
    b["panel"] = "different"
    with pytest.raises(ValueError, match="different frozen"):
        ep.compare_results(a, b)
    b["panel"] = a["panel"]
    b["policy"]["backend"] = "fake-in-process"
    with pytest.raises(ValueError, match="unlike"):
        ep.compare_results(a, b)
    b["policy"].update(backend="real", catalog_hash=33)
    with pytest.raises(ValueError, match="hashes differ"):
        ep.compare_results(a, b)


def test_panel_rejects_duplicate_canonical_seed_and_ascensions():
    with pytest.raises(ValueError, match="duplicate canonical"):
        ep.Panel("duplicate", ("000000000001", "OOOOOOOOOOOI"), ("IRONCLAD",), (0,))
    with pytest.raises(ValueError, match="duplicate panel ascensions"):
        ep.Panel("duplicate", ("000000000001",), ("IRONCLAD",), (0, 0))
    with pytest.raises(ValueError, match="invalid panel ascensions"):
        ep.Panel("bad", ("000000000001",), ("IRONCLAD",), (True,))


@pytest.mark.parametrize("backend_args,backend,expected", [
    (["--host-cmd", "real-host-wrapper"], "real", (11, 22)),
    (["--real"], "real", (11, 22)),
    (["--fake-proc"], "fake-subprocess", None),
    (["--fake"], "fake-in-process", None),
])
def test_cli_backend_selection_hashes_and_provenance(monkeypatch, backend_args, backend, expected):
    panel = ep.Panel("test", ("000000000001",), ("IRONCLAD",), (0,))
    monkeypatch.setattr(ep, "load_panel", lambda path: panel)
    tok = SimpleNamespace(config=SimpleNamespace(mask_reward_relic_before_card=False))
    flags = int(ResetFlag.HIDDEN) | 3
    monkeypatch.setattr(ep, "load_policy_net", lambda *a, **k: (
        object(), tok, 42, {"vocab_hash": 11, "catalog_hash": 22, "actor_reset_flags": flags}
    ))
    monkeypatch.setattr(ep, "TorchPolicy", lambda *a, **k: object())
    seen = {}
    host = SimpleNamespace(close=lambda: seen.update(closed=True))

    def make_hosts(sec, envs, **kw):
        seen.update(hashes=kw.get("expected_hashes"), section=sec)
        return [host]

    def evaluate(*a, **kw):
        seen.update(info=kw["policy_info"], flags=kw["reset_flags"])
        return SimpleNamespace(partial=False, expected_episodes=1, completed_episodes=1,
                               stop_reason="complete", summary={"all": {"failures": {}}}), Path("mock.json")

    monkeypatch.setattr(ep, "make_hosts", make_hosts)
    monkeypatch.setattr(ep, "_fake_hosts", lambda *a, **k: [host])
    monkeypatch.setattr(ep, "evaluate", evaluate)
    assert ep.main(["eval", "--panel", "test", "--checkpoint", "fake.pt", *backend_args]) == 0
    assert seen["info"]["backend"] == backend and seen["flags"] == 3
    assert seen.get("hashes") == expected
    assert seen["closed"]


def test_eval_command_requires_one_backend():
    for args in ([], ["--host-cmd", "real", "--fake"]):
        with pytest.raises(SystemExit) as exc:
            ep.main(["eval", "--panel", "test", "--uniform", *args])
        assert exc.value.code == 2

def test_evaluate_cannot_attest_unchecked_real_host():
    panel = ep.Panel("test", ("000000000001",), ("IRONCLAD",), (0,))
    with pytest.raises(ValueError, match="on every host"):
        ep.evaluate(panel, None, None, [SimpleNamespace(expected_hashes=None)], tag="test",
                    policy_info={"backend": "real", "vocab_hash": 11, "catalog_hash": 22})


@pytest.mark.parametrize("setting,value", [
    ("reset_flags", 795), ("weights", "online"), ("mode", "sample"), ("temperature", 0.5),
    ("mask_reward_relic_before_card", True), ("max_episode_decisions", 120),
    ("kind", "uniform"), ("max_episode_decisions", True),
])
def test_compare_requires_matching_settings_or_explicit_diagnostic(setting, value):
    a, b = _result(), _result()
    b["policy"][setting] = value
    with pytest.raises(ValueError, match=setting):
        ep.compare_results(a, b)
    diagnostic = ep.compare_results(a, b, diagnostic=True)
    assert diagnostic["diagnostic"] and not diagnostic["settings_verified"]
    assert setting in diagnostic["settings_differences"]


def test_compare_reports_unattested_legacy_optional_settings():
    a, b = _result(), _result()
    fresh = ep.compare_results(a, b)
    assert fresh["settings_verified"] and not fresh["diagnostic"]
    for field in ("mask_reward_relic_before_card", "max_episode_decisions"):
        del a["policy"][field]
        del b["policy"][field]
    legacy = ep.compare_results(a, b)
    assert not legacy["settings_verified"] and not legacy["diagnostic"]
    assert set(legacy["unverified_settings"]) == {"mask_reward_relic_before_card", "max_episode_decisions"}
    b["policy"]["max_episode_decisions"] = 0
    with pytest.raises(ValueError, match="max_episode_decisions"):
        ep.compare_results(a, b)
    assert not ep.compare_results(a, b, diagnostic=True)["settings_verified"]
    del a["policy"]["temperature"]
    with pytest.raises(ValueError, match="temperature"):
        ep.compare_results(a, b)


def test_compare_rejects_hidden_reset_for_ordinary_claims():
    a, b = _result(), _result()
    a["policy"]["reset_flags"] = b["policy"]["reset_flags"] = int(ResetFlag.HIDDEN) | 3
    with pytest.raises(ValueError, match="hidden_reset"):
        ep.compare_results(a, b)
    assert ep.compare_results(a, b, diagnostic=True)["diagnostic"]


def test_diagnostic_mode_keeps_integrity_gates():
    a, b = _result(), _result()
    b["policy"]["backend"] = "fake-in-process"
    with pytest.raises(ValueError, match="unlike"):
        ep.compare_results(a, b, diagnostic=True)
    b = _result()
    b["policy"]["catalog_hash"] = 33
    with pytest.raises(ValueError, match="hashes differ"):
        ep.compare_results(a, b, diagnostic=True)
    b = _result()
    b["partial"] = True
    with pytest.raises(ValueError, match="incomplete"):
        ep.compare_results(a, b, diagnostic=True)


def test_fake_backend_is_marked_diagnostic():
    r = ep.compare_results(_result("fake-in-process"), _result("fake-in-process"))
    assert r["diagnostic"]


@pytest.mark.parametrize("override", [None, "alternate.json"])
@pytest.mark.parametrize("recorded_hash", [None, 99, 0])
def test_catalog_mismatch_rejected_before_model_load(monkeypatch, override, recorded_hash):
    extra = {"vocab": "synthetic", "vocab_hash": 11, "catalog": "default.json"}
    if recorded_hash is not None:
        extra["catalog_hash"] = recorded_hash
    monkeypatch.setattr(ep.torch, "load", lambda *a, **k: {"extra": extra})
    monkeypatch.setattr(ep, "Vocab", lambda obj: SimpleNamespace(hash=11))
    monkeypatch.setattr(ep, "load_catalog", lambda src, vocab: SimpleNamespace(hash=22))
    def no_model(*a, **k):
        pytest.fail("must not initialize model with invalid loaded catalog")
    monkeypatch.setattr(ep, "SpireNet", no_model)
    with pytest.raises(ValueError, match="loaded catalog differs"):
        ep.load_policy_net("dummy.pt", device="cpu", catalog_path=override)


@pytest.mark.parametrize("existing", ["summary", "episodes", "dangling-summary", "dangling-episodes"])
def test_result_reservation_refuses_existing_artifacts(tmp_path, existing):
    path, log = ep._result_paths(tmp_path, "panel", "old")
    path.parent.mkdir()
    target = log if existing.endswith("episodes") else path
    if existing.startswith("dangling"):
        target.symlink_to(tmp_path / "missing")
    else:
        target.write_bytes(b"existing result")
    with pytest.raises(FileExistsError, match="already used"):
        ep._reserve_result(tmp_path, "panel", "old")
    if existing.startswith("dangling"):
        assert target.is_symlink()
    else:
        assert target.read_bytes() == b"existing result"
    if target == path:
        assert not log.exists()


def test_result_tag_has_single_winner_under_concurrent_reservation(tmp_path):
    def reserve(_):
        try:
            return ep._reserve_result(tmp_path, "panel", "tag")
        except FileExistsError:
            return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(reserve, range(24)))
    assert len([r for r in results if r is not None]) == 1
    summary, log = next(r for r in results if r is not None)
    assert log.is_file() and not summary.exists()


def test_summary_publication_never_overwrites_and_leaves_no_tempfile(tmp_path):
    path = tmp_path / "result.json"
    ep._publish_summary(path, {"version": 1})
    assert json.loads(path.read_text()) == {"version": 1}
    with pytest.raises(FileExistsError):
        ep._publish_summary(path, {"version": 2})
    assert json.loads(path.read_text()) == {"version": 1}
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("panel,tag", [("../outside", "tag"), ("panel", "../outside")])
def test_result_paths_refuse_path_components(tmp_path, panel, tag):
    with pytest.raises(ValueError, match="single filename"):
        ep._reserve_result(tmp_path, panel, tag)
    assert not list(tmp_path.iterdir())


def test_eval_publishes_effective_settings_and_cannot_reuse_result_tag(vocab, tmp_path, monkeypatch):
    panel = ep.Panel("tag-test", ("000000000001",), ("IRONCLAD",), (0,))
    tok = ep.Tokenizer(vocab)
    host = ep.FakeHost(vocab, config=ep.FakeHostConfig(mean_decisions=3, abort_prob=0.0, hashes=False))
    try:
        res, path = ep.evaluate(panel, ep.UniformPolicy(0), tok, [host], tag="single-use", out_dir=tmp_path,
                                policy_info={"backend": "fake-in-process", "kind": "uniform",
                                             "mask_reward_relic_before_card": True, "max_episode_decisions": 999},
                                max_episode_decisions=2)
        assert res.policy["mask_reward_relic_before_card"] == tok.config.mask_reward_relic_before_card
        assert res.policy["max_episode_decisions"] == 2
        log = path.with_suffix(".episodes.jsonl")
        before = (path.read_bytes(), log.read_bytes())
        def no_actor(*a, **k):
            pytest.fail("tag reuse must fail before an actor starts")
        monkeypatch.setattr(ep, "Actor", no_actor)
        with pytest.raises(FileExistsError, match="already used"):
            ep.evaluate(panel, ep.UniformPolicy(0), tok, [host], tag="single-use", out_dir=tmp_path,
                        policy_info={})
        assert before == (path.read_bytes(), log.read_bytes())
    finally:
        host.close()
