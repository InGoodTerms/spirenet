"""Fixed seed panels, checkpoint evaluation and the statistics for claims (DESIGN 3.3, design-review 4).

* Panel = a frozen list of 12-character game seeds (alphabet of ``SeedHelper``) x a set of
  configurations (lineup x ascension); every seed is played once per configuration. Panels live
  in ``eval/panels/<name>.json`` and are never overwritten; their seeds are excluded from training
  (``spire.train.panel_seeds``).
* :func:`evaluate` plays a panel with a policy (EMA weights of a checkpoint by default, greedy or
  with a temperature) on real or fake hosts through :class:`spire.actor.Actor` in eval mode.
  Every episode is appended to ``<result>.episodes.jsonl`` as it ends; the summary goes to
  ``eval/results/<panel>/<tag>.json``. Result tags are single-use, including interrupted rounds.
  Failures (aborted / lost / ERROR / overflow) stay in the
  diagnostic denominator: the reported win rate is wins / all episodes. Incomplete or failed
  results are ineligible for formal paired or sequential claims.
* Statistics: Wilson intervals (two-sided, and the one-sided lower bound for "rate > target"
  claims), McNemar's exact test for two checkpoints on the same panel (pairs by seed and
  configuration), Wald's SPRT for sequential claims.

CLI::

    python -B -m spire.evalpanel make --name dev-a0 --seeds 512 --lineups IRONCLAD SILENT --asc 0
    python -B -m spire.evalpanel eval --panel dev-a0 --checkpoint runs/x/ckpt/latest.pt --fake
    python -B -m spire.evalpanel compare A.json B.json
    python -B -m spire.evalpanel sprt result.json --p0 0.9 --p1 0.95
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Literal, Mapping, Sequence

import numpy as np
import torch

from .actor import (
    Actor,
    ActorConfig,
    EpisodeJob,
    JobList,
    MAX_ASCENSION,
    Policy,
    TorchPolicy,
    UniformPolicy,
    canonical_seed,
    parse_lineup,
    random_seed,
    seed_to_wire,
)
from .host import Host, real_host_spec
from .metrics import EpisodeRecord, JsonlWriter, canonical_lineup, lineup_key, read_jsonl, wilson_interval, wilson_lower
from .model import ModelConfig, SpireNet
from .tactical_mech import require_localization_tables
from .proto import Frame
from .schema import ResetFlag, reset_flags_for
from .synth import FakeHost, FakeHostConfig
from .tokenize import Tokenizer, TokenizerConfig
from .train import REPO, HostSection, TrainConfig, build, load_vocab, make_hosts, panel_seeds, select_device
from .vocab import Catalog, Vocab, make_synthetic_catalog, make_synthetic_vocab

PANEL_DIR = REPO / "eval" / "panels"
RESULT_DIR = REPO / "eval" / "results"
__all__ = ["Panel", "make_panel", "save_panel", "load_panel", "evaluate", "summarize", "paired_compare",
           "compare_results", "validate_complete_result", "mcnemar_exact", "SPRT", "wilson_interval", "wilson_lower", "load_policy_net", "load_catalog"]


# =========================================================================== panels


@dataclass(frozen=True)
class Panel:
    name: str
    seeds: tuple[str, ...]
    lineups: tuple[str, ...]  # "IRONCLAD" / "IRONCLAD+SILENT+..."
    ascensions: tuple[int, ...]
    created: str = ""
    generator: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        lineups = tuple(canonical_lineup(lineup) for lineup in self.lineups)
        assert len(set(lineups)) == len(lineups), "duplicate canonical panel lineups"
        seeds = tuple(canonical_seed(s) for s in self.seeds)
        if not seeds or not lineups or not self.ascensions:
            raise ValueError("panel needs seeds, lineups and ascensions")
        if len(set(seeds)) != len(seeds):
            raise ValueError("duplicate canonical panel seeds")
        for seed in seeds:
            seed_to_wire(seed)  # validate exact host seed grammar
        if any(type(a) is not int or not 0 <= a <= MAX_ASCENSION for a in self.ascensions):
            raise ValueError("invalid panel ascensions")
        if len(set(self.ascensions)) != len(self.ascensions):
            raise ValueError("duplicate panel ascensions")
        object.__setattr__(self, "seeds", seeds)
        object.__setattr__(self, "lineups", lineups)

    @property
    def configs(self) -> list[tuple[str, int]]:
        return [(lu, a) for lu in self.lineups for a in self.ascensions]

    def jobs(self, vocab: Vocab, configs: Sequence[tuple[str, int]] | None = None) -> list[EpisodeJob]:
        """Every seed once per configuration, seed-major (configurations interleave over time)."""
        cfgs = [(canonical_lineup(lu), a) for lu, a in configs] if configs is not None else self.configs
        if not cfgs or len(set(cfgs)) != len(cfgs) or not set(cfgs) <= set(self.configs):
            raise ValueError("evaluation configurations must be a nonempty unique subset of the frozen panel")
        ids = {lu: parse_lineup(lu, vocab) for lu, _ in cfgs}
        return [EpisodeJob(ids[lu], lu, a, s, f"{i}") for i, s in enumerate(self.seeds) for lu, a in cfgs]

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "seeds": list(self.seeds), "lineups": list(self.lineups),
                "ascensions": list(self.ascensions), "created": self.created, "generator": dict(self.generator)}

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "Panel":
        return cls(d["name"], tuple(d["seeds"]), tuple(d["lineups"]), tuple(d["ascensions"]),
                   d.get("created", ""), d.get("generator", {}))


def make_panel(name: str, n_seeds: int, lineups: Sequence[str], ascensions: Sequence[int], *,
               rng_seed: int | None = None, exclude: Iterable[str] = ()) -> Panel:
    """``n_seeds`` distinct seeds not in ``exclude``; ``rng_seed=None`` draws from the OS CSPRNG."""
    if n_seeds < 1 or not lineups or not ascensions:
        raise ValueError("a panel needs seeds, lineups and ascensions")
    taken = {canonical_seed(s) for s in exclude}
    rng = None if rng_seed is None else np.random.default_rng(rng_seed)
    seeds: list[str] = []
    while len(seeds) < n_seeds:
        s = random_seed(rng)
        if s not in taken:
            taken.add(s)
            seeds.append(s)
    return Panel(name, tuple(seeds), tuple(lineups), tuple(ascensions),
                 dt.datetime.now().isoformat(timespec="seconds"),
                 {"source": "csprng" if rng_seed is None else "pcg64", "rng_seed": rng_seed})


def save_panel(panel: Panel, directory: Path = PANEL_DIR) -> Path:
    """Write ``<directory>/<name>.json``; an existing panel of that name is never replaced."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{panel.name}.json"
    if path.exists():
        existing = load_panel(path)
        if (existing.seeds, existing.lineups, existing.ascensions) != (panel.seeds, panel.lineups, panel.ascensions):
            raise FileExistsError(f"panel {panel.name!r} exists with different seeds/configurations: panels are frozen")
        return path
    path.write_text(json.dumps(panel.to_dict(), indent=1), encoding="utf-8")
    return path


def load_panel(name_or_path: str | Path, directory: Path = PANEL_DIR) -> Panel:
    p = Path(name_or_path)
    if not p.suffix:
        p = directory / f"{name_or_path}.json"
    return Panel.from_dict(json.loads(p.read_text(encoding="utf-8")))


# =========================================================================== statistics


def binom_cdf(k: int, n: int) -> float:
    """P(X <= k) for X ~ Binomial(n, 1/2), exact (integer arithmetic)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return sum(math.comb(n, i) for i in range(k + 1)) / 2**n


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value for ``b`` / ``c`` discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * binom_cdf(min(b, c), n))


@dataclass
class SPRT:
    """Wald's sequential probability ratio test of H0: p = p0 against H1: p = p1 (p1 > p0).

    Feed outcomes with :meth:`update`; ``decision`` becomes ``"H1"`` (accept p1: the claim
    holds), ``"H0"``, or stays ``"continue"``. Error rates ``alpha`` (false H1) and ``beta``.
    """

    p0: float
    p1: float
    alpha: float = 0.05
    beta: float = 0.05
    n: int = 0
    k: int = 0
    llr: float = 0.0
    decision: Literal["continue", "H0", "H1"] = "continue"

    def __post_init__(self) -> None:
        if not 0 < self.p0 < self.p1 < 1:
            raise ValueError("need 0 < p0 < p1 < 1")
        self.upper = math.log((1 - self.beta) / self.alpha)
        self.lower = math.log(self.beta / (1 - self.alpha))
        self._w = math.log(self.p1 / self.p0)
        self._l = math.log((1 - self.p1) / (1 - self.p0))

    def update(self, win: bool) -> str:
        if self.decision != "continue":
            return self.decision
        self.n += 1
        self.k += int(win)
        self.llr += self._w if win else self._l
        if self.llr >= self.upper:
            self.decision = "H1"
        elif self.llr <= self.lower:
            self.decision = "H0"
        return self.decision

    def run(self, outcomes: Iterable[bool]) -> str:
        for w in outcomes:
            if self.update(w) != "continue":
                break
        return self.decision

    def as_dict(self) -> dict[str, Any]:
        return {"p0": self.p0, "p1": self.p1, "alpha": self.alpha, "beta": self.beta, "n": self.n, "k": self.k,
                "llr": self.llr, "upper": self.upper, "lower": self.lower, "decision": self.decision}


def summarize(records: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per configuration (``lineup|A<asc>``) and pooled (``"all"``): wins / all episodes with
    Wilson 95% interval and one-sided 95% lower bound; failures counted and kept as non-wins."""
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for r in records:
        groups.setdefault(lineup_key(r["lineup"], r["ascension"]), []).append(r)
    groups["all"] = list(records)
    out: dict[str, dict[str, Any]] = {}
    for key, rs in groups.items():
        n = len(rs)
        wins = sum(r["result"] == "win" for r in rs)
        lo, hi = wilson_interval(wins, n)
        fails: dict[str, int] = {}
        for r in rs:
            if r["result"] not in ("win", "loss"):
                fails[r["result"]] = fails.get(r["result"], 0) + 1
        out[key] = {"n": n, "wins": wins, "win_rate": wins / n if n else None, "lo": lo, "hi": hi,
                    "lower_one_sided": wilson_lower(wins, n), "failures": fails,
                    "mean_floor": float(np.mean([r["floor"] for r in rs])) if n else None}
    return out


def summarize_strata(records: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """:func:`summarize` per ``lineup|A<asc>|<act1>`` (the Act 1 variant the episode got, from the frame's act
    id; records without it under ``?``) plus, per configuration, the act-1 stratified win rate
    ``sum_v share_v * rate_v`` with the panel's own shares (``stratified``) - comparable between checkpoints even
    when failures make the realised act-1 mix differ."""
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for r in records:
        groups.setdefault(f"{lineup_key(r['lineup'], r['ascension'])}|{r.get('act1') or '?'}", []).append(r)
    out: dict[str, dict[str, Any]] = {}
    for key, rs in sorted(groups.items()):
        out[key] = {k: v for k, v in summarize(rs).items() if k == "all"}["all"]
    by_cfg: dict[str, list[str]] = {}
    for key in out:
        by_cfg.setdefault(key.rsplit("|", 1)[0], []).append(key)
    for cfg_key, keys in by_cfg.items():
        n = sum(out[k]["n"] for k in keys)
        if n:
            out[cfg_key + "|stratified"] = {"n": n, "win_rate": sum(out[k]["n"] / n * (out[k]["win_rate"] or 0.0)
                                                                    for k in keys),
                                            "act1_share": {k.rsplit("|", 1)[1]: out[k]["n"] / n for k in keys}}
    return out


def _pair_key(r: Mapping[str, Any]) -> tuple[str, str, int]:
    if not isinstance(r, Mapping) or not isinstance(r.get("seed"), str) or not isinstance(r.get("lineup"), str):
        raise ValueError("episode key must contain seed and lineup strings")
    seed = canonical_seed(r["seed"])
    seed_to_wire(seed)
    asc = r.get("ascension")
    if type(asc) is not int or not 0 <= asc <= MAX_ASCENSION:
        raise ValueError("invalid episode ascension")
    try:
        return seed, canonical_lineup(r["lineup"]), asc
    except AssertionError as exc:
        raise ValueError("invalid episode lineup") from exc


def _key_digest(keys: Iterable[tuple[str, str, int]]) -> str:
    """Order-independent fingerprint of the exact expected canonical keys (no raw seeds in metadata)."""
    payload = json.dumps(sorted(keys), separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _index_episodes(records: Sequence[Mapping[str, Any]], *, require_finished: bool = True
                    ) -> dict[tuple[str, str, int], bool]:
    index: dict[tuple[str, str, int], bool] = {}
    for r in records:
        key = _pair_key(r)
        if key in index:
            raise ValueError("duplicate canonical episode key")
        if require_finished and r.get("result") not in ("win", "loss"):
            raise ValueError("nonterminal or failed episode; not eligible for statistical claims")
        index[key] = r["result"] == "win"
    return index


def validate_complete_result(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Fail closed for claims: only newly attested, complete, failure-free frozen panel results."""
    required = {"panel", "policy", "episodes", "expected_episodes", "completed_episodes", "partial",
                "stop_reason", "expected_key_sha256", "summary"}
    if not required <= result.keys():
        raise ValueError("result is missing validation metadata (legacy or incomplete result)")
    eps = result["episodes"]
    n = result["expected_episodes"]
    if (not isinstance(eps, list) or type(n) is not int or n <= 0
            or type(result["completed_episodes"]) is not int
            or result["completed_episodes"] != n or len(eps) != n
            or result["partial"] is not False or result["stop_reason"] != "complete"):
        raise ValueError("result is incomplete or has inconsistent counts")
    index = _index_episodes(eps)
    if _key_digest(index) != result["expected_key_sha256"]:
        raise ValueError("actual episode keys do not match the frozen expected key digest")
    if not isinstance(result["policy"], Mapping) or not isinstance(result["summary"], Mapping):
        raise ValueError("invalid result policy/summary metadata")
    backend = result["policy"].get("backend")
    if backend not in ("real", "fake-in-process", "fake-subprocess"):
        raise ValueError("result has no explicit backend provenance")
    if backend == "real":
        if any(type(result["policy"].get(k)) is not int or result["policy"][k] == 0
               for k in ("vocab_hash", "catalog_hash")):
            raise ValueError("real result is missing expected frame hashes")
        if type(result["policy"].get("reset_flags")) is not int:
            raise ValueError("real result is missing RESET flag provenance")
    expected_summary = summarize(eps)
    if result["summary"].keys() != expected_summary.keys():
        raise ValueError("result summary configurations disagree with episode rows")
    for group, expected in expected_summary.items():
        actual = result["summary"][group]
        if not isinstance(actual, Mapping) or any(actual.get(k) != expected[k]
                                                   for k in ("n", "wins", "win_rate", "failures")):
            raise ValueError("result summary disagrees with episode rows")
    return eps


def _comparison_settings(a: Mapping[str, Any], b: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """Return mismatched and unattested settings; missing optional legacy metadata is never inferred."""
    differences: list[str] = []
    unverified: list[str] = []

    def check(key: str, valid: Callable[[Any], bool], *, legacy: bool = False) -> None:
        if key not in a and key not in b and legacy:
            unverified.append(key)
        elif not valid(a.get(key)) or not valid(b.get(key)) or a[key] != b[key]:
            differences.append(key)

    check("kind", lambda v: v in ("uniform", "checkpoint"))
    check("reset_flags", lambda v: type(v) is int and v >= 0)
    if any(type(p.get("reset_flags")) is int and p["reset_flags"] & int(ResetFlag.HIDDEN) for p in (a, b)):
        differences.append("hidden_reset")
    if a.get("kind") == "checkpoint" or b.get("kind") == "checkpoint":
        check("weights", lambda v: v in ("ema", "online"))
        check("mode", lambda v: v in ("greedy", "sample"))
        check("temperature", lambda v: type(v) is int or (type(v) is float and math.isfinite(v)))
        for p in (a, b):
            if p.get("kind") == "checkpoint" and type(p.get("temperature")) in (int, float):
                if (p.get("mode") == "greedy") != (p["temperature"] <= 0):
                    if "mode/temperature" not in differences:
                        differences.append("mode/temperature")
    check("mask_reward_relic_before_card", lambda v: type(v) is bool, legacy=True)
    check("max_episode_decisions", lambda v: type(v) is int and v >= 0, legacy=True)
    return differences, unverified


def compare_results(a: Mapping[str, Any], b: Mapping[str, Any], *, diagnostic: bool = False) -> dict[str, Any]:
    """Compare complete, matched panels. Mismatched policy/RESET settings require explicit diagnostic mode.

    Diagnostic mode does not waive panel identity, backend, frame hash, completeness or failure checks.
    Old audit results with both optional settings absent remain comparable, but are explicitly unattested.
    Fake-backend comparisons are diagnostic regardless of the supplied option.
    """
    ea, eb = validate_complete_result(a), validate_complete_result(b)
    if a["panel"] != b["panel"] or a["expected_key_sha256"] != b["expected_key_sha256"]:
        raise ValueError("results belong to different frozen panel keys")
    pa, pb = a["policy"], b["policy"]
    if pa["backend"] != pb["backend"]:
        raise ValueError("cannot compare unlike evaluation backends")
    if pa["backend"] == "real" and any(pa[k] != pb[k] for k in ("vocab_hash", "catalog_hash")):
        raise ValueError("real result frame hashes differ")
    differences, unverified = _comparison_settings(pa, pb)
    if differences and not diagnostic:
        raise ValueError("evaluation settings differ or are invalid: " + ", ".join(differences)
                         + "; use --diagnostic only for deliberate comparisons, not promotion")
    return {"backend": pa["backend"], "diagnostic": diagnostic or pa["backend"] != "real",
            "settings_verified": not differences and not unverified,
            "settings_differences": differences, "unverified_settings": unverified,
            **paired_compare(ea, eb)}


def paired_compare(a: Sequence[Mapping[str, Any]], b: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """McNemar on episodes matched by (seed, lineup, ascension); per configuration and pooled.
    ``a_only`` = pairs A won and B did not, ``b_only`` the reverse; ``diff`` = A rate - B rate."""
    ia, ib = _index_episodes(a), _index_episodes(b)
    if not ia or ia.keys() != ib.keys():
        raise ValueError("paired comparison requires identical, nonempty canonical episode key sets")
    common = sorted(ia)
    groups: dict[str, list[tuple[str, str, int]]] = {"all": common}
    for k in common:
        groups.setdefault(lineup_key(k[1], k[2]), []).append(k)
    out: dict[str, Any] = {"unmatched_a": len(ia) - len(common), "unmatched_b": len(ib) - len(common)}
    for key, ks in groups.items():
        a_only = sum(ia[k] and not ib[k] for k in ks)
        b_only = sum(ib[k] and not ia[k] for k in ks)
        n = len(ks)
        out[key] = {"pairs": n, "both": sum(ia[k] and ib[k] for k in ks), "neither": sum(not ia[k] and not ib[k]
                                                                                        for k in ks),
                    "a_only": a_only, "b_only": b_only, "a_rate": sum(ia[k] for k in ks) / n if n else None,
                    "b_rate": sum(ib[k] for k in ks) / n if n else None,
                    "diff": (a_only - b_only) / n if n else None, "p_mcnemar": mcnemar_exact(a_only, b_only)}
    return out


# =========================================================================== evaluation


def load_catalog(src: str, vocab: Vocab) -> Catalog | None:
    """A checkpoint's catalog source (``extra["catalog"]``): ``"synthetic"``, ``"none"`` or a catalog.json path."""
    if src == "synthetic":
        return Catalog(make_synthetic_catalog(vocab, seed=1), vocab)
    return None if src == "none" else Catalog.load(src, vocab)


def load_policy_net(checkpoint: str | Path, *, device: str = "cuda", weights: Literal["ema", "online"] = "ema",
                    vocab_path: str | Path | None = None, catalog_path: str | Path | None = None
                    ) -> tuple[SpireNet, Tokenizer, int, dict[str, Any]]:
    """Rebuild the network of a training checkpoint (``Learner.save`` with the train ``extra``)."""
    ck = torch.load(Path(checkpoint), map_location="cpu", weights_only=True)
    extra = ck.get("extra")
    if not extra:
        raise ValueError(f"{checkpoint}: no model description ('extra'); not a spire.train checkpoint")
    vocab_src = str(vocab_path) if vocab_path is not None else extra["vocab"]
    catalog_src = str(catalog_path) if catalog_path is not None else extra["catalog"]
    if "host" in (vocab_src, catalog_src):  # checkpoints written before the paths were resolved at save time
        spec = real_host_spec()
        vocab_src = str(spec.vocab) if vocab_src == "host" else vocab_src
        catalog_src = str(spec.catalog) if catalog_src == "host" else catalog_src
    vocab = Vocab(make_synthetic_vocab()) if vocab_src == "synthetic" else Vocab.load(vocab_src)
    if vocab.hash != extra["vocab_hash"]:
        raise ValueError("vocab differs from the one the checkpoint was trained with")
    catalog = load_catalog(catalog_src, vocab)
    actual_catalog_hash = 0 if catalog is None else catalog.hash
    # Early synthetic/no-catalog test checkpoints may have no hash field; no real catalog
    # may use that exception, and an explicitly recorded hash must always match, even with no override.
    legacy_no_catalog = ("catalog_hash" not in extra and catalog_path is None
                         and extra.get("catalog") == "none" and catalog is None)
    if not legacy_no_catalog and (type(extra.get("catalog_hash")) is not int
                                  or actual_catalog_hash != extra["catalog_hash"]):
        raise ValueError("loaded catalog differs from the checkpoint catalog")
    tok = Tokenizer(vocab, build(TokenizerConfig, extra["tokenizer"]))
    model_config = build(ModelConfig, extra["model_config"])
    if (model_config.tactical_mech or model_config.class_deck_mech) and catalog is not None:
        require_localization_tables()
    net = SpireNet(tok.layout, model_config, catalog)
    net.load_state_dict(ck["ema" if weights == "ema" else "model"])
    return net.to(torch.device(device)).eval(), tok, int(ck["counters"]["version"]), extra


@dataclass
class EvalResult:
    panel: str
    tag: str
    policy: dict[str, Any]
    episodes: list[dict[str, Any]]
    summary: dict[str, dict[str, Any]]
    started: str
    seconds: float
    hosts: str
    expected_episodes: int
    completed_episodes: int
    partial: bool
    stop_reason: str
    strata: dict[str, dict[str, Any]] = field(default_factory=dict)  # summarize_strata (act-1 variant)
    decisions: int = 0
    expected_key_sha256: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _NoticeJobs(JobList):
    """:class:`JobList` that tells ``on_job(env_id, job)`` which job an env starts (before its RESET is sent)."""

    def __init__(self, jobs: Sequence[EpisodeJob], on_job: Callable[[int, EpisodeJob | None], None]) -> None:
        super().__init__(jobs)
        self.on_job = on_job

    def next_job(self, env_id: int) -> EpisodeJob | None:
        job = super().next_job(env_id)
        self.on_job(env_id, job)
        return job


def _result_paths(out_dir: Path, panel: str, tag: str) -> tuple[Path, Path]:
    # Panel and tag are file names, not caller-supplied relative/absolute paths.
    for value in (panel, tag):
        if not value or value in (".", "..") or Path(value).name != value:
            raise ValueError("evaluation panel and tag must be single filename components")
    out = out_dir / panel
    return out / f"{tag}.json", out / f"{tag}.episodes.jsonl"


def _result_exists(path: Path) -> bool:
    # Treat dangling symlinks as occupied, too.
    return os.path.lexists(path)


class ResultTagUsed(FileExistsError):
    """A prior or concurrent evaluator already owns this tag."""


def _reserve_result(out_dir: Path, panel: str, tag: str) -> tuple[Path, Path]:
    """Reserve a round via exclusive episode log creation; never reuse any existing result."""
    path, episodes_path = _result_paths(out_dir, panel, tag)
    path.parent.mkdir(parents=True, exist_ok=True)
    if _result_exists(path):
        raise ResultTagUsed(f"evaluation result tag already used: {path}")
    try:
        with episodes_path.open("x", encoding="utf-8"):
            pass
    except FileExistsError as exc:
        raise ResultTagUsed(f"evaluation result tag already used: {episodes_path}") from exc
    return path, episodes_path


def _publish_summary(path: Path, summary: Mapping[str, Any]) -> None:
    """Atomically publish fully written JSON, failing rather than replacing if the name exists."""
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", suffix=".tmp", delete=False) as f:
            tmp = Path(f.name)
            json.dump(summary, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        # Same-directory hard link is atomic and refuses existing destinations, unlike os.replace.
        os.link(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def evaluate(panel: Panel, policy: Policy, tokenizer: Tokenizer, hosts: Sequence[Host], *, tag: str,
             policy_info: Mapping[str, Any], configs: Sequence[tuple[str, int]] | None = None,
             out_dir: Path = RESULT_DIR, hosts_info: str = "", max_batch: int = 128,
             max_episode_decisions: int = 0, round_budget_s: float = 1200.0,
             stop: Callable[[], bool] | None = None,
             on_decision: Callable[[int, Frame, int], None] | None = None,
             override: Any = None,
             on_job: Callable[[int, EpisodeJob | None], None] | None = None,
             reset_flags: int | None = None,
             episode_extra: Callable[[Mapping[str, Any]], Mapping[str, Any] | None] | None = None
             ) -> tuple[EvalResult, Path]:
    """Play the panel up to ``round_budget_s`` or ``stop()`` (polled by the actor loop); ``on_decision`` is
    :class:`~spire.actor.Actor`'s per-decision callback (env id, frame, chosen action row); ``override`` its
    evaluation-only action override (:data:`spire.actor.Override`); ``on_job(env_id, job)`` is told which job an env
    starts (before its RESET; None = the env goes idle).

    Summaries contain completed episodes only and explicitly mark partial rounds. Interrupted episodes remain
    in the JSONL log as ``shutdown``; all decisions, including unfinished games, count toward evaluation cost.
    The caller closes the hosts after the round, including any requests still in flight at interruption.
    """
    assert max_episode_decisions >= 0
    assert round_budget_s > 0
    if policy_info.get("backend") == "real":
        hashes = (policy_info.get("vocab_hash"), policy_info.get("catalog_hash"))
        if (not hosts or any(type(h) is not int or h == 0 for h in hashes)
                or any(h.expected_hashes != hashes for h in hosts)):
            raise ValueError("real evaluation requires matching expected frame hashes on every host")
    jobs = panel.jobs(tokenizer.vocab, configs)
    expected_keys = {(j.seed, j.lineup, j.ascension) for j in jobs}
    flags = (
        reset_flags_for(tokenizer.config.forecast, calc=tokenizer.config.calc,
                        map_in_combat=tokenizer.config.route_summary,
                        known_draw_positions=tokenizer.config.known_draw_positions,
                        structured_obs=tokenizer.config.structured_obs,
                        public_inputs_v2=tokenizer.config.public_inputs_v2)
        if reset_flags is None else int(reset_flags)
    )
    path, episodes_path = _reserve_result(out_dir, panel.name, tag)
    ep_log = JsonlWriter(episodes_path)
    episodes: list[dict[str, Any]] = []

    def on_episode(rec: EpisodeRecord) -> None:
        d = rec.as_dict()
        if episode_extra is not None:
            extra_fields = episode_extra(d)
            if extra_fields:
                d.update(extra_fields)
        if rec.result != "shutdown":
            episodes.append(d)
        ep_log.write(d)

    started = dt.datetime.now().isoformat(timespec="seconds")
    t0 = time.monotonic()
    stop_reason = "complete"

    def round_stopped() -> bool:
        nonlocal stop_reason
        if stop is not None and stop():
            stop_reason = "shutdown"
            return True
        if time.monotonic() - t0 >= round_budget_s:
            stop_reason = "round_budget"
            return True
        return False

    try:
        actor = Actor(hosts, policy, tokenizer, JobList(jobs) if on_job is None else _NoticeJobs(jobs, on_job),
                      ActorConfig(mode="eval", max_batch=max_batch, max_episode_decisions=max_episode_decisions,
                                  reset_flags=flags),
                      on_episode=on_episode, on_decision=on_decision, override=override)
        counters = actor.run(round_stopped)
    finally:
        ep_log.close()
    actual_keys = _index_episodes(episodes, require_finished=False).keys()
    if not actual_keys <= expected_keys:
        raise ValueError("evaluation returned episode keys outside the requested panel")
    partial = actual_keys != expected_keys
    if partial and stop_reason == "complete":
        raise ValueError(f"evaluation incomplete: {len(episodes)} of {len(jobs)}")
    if not partial:
        stop_reason = "complete"
    info = {**policy_info, "reset_flags": flags,
            "mask_reward_relic_before_card": tokenizer.config.mask_reward_relic_before_card,
            "max_episode_decisions": max_episode_decisions}
    res = EvalResult(panel.name, tag, info, episodes, summarize(episodes), started,
                     time.monotonic() - t0, hosts_info, len(jobs), len(episodes), partial, stop_reason,
                     summarize_strata(episodes), counters.decisions, _key_digest(expected_keys))
    _publish_summary(path, res.to_dict())
    return res, path


# =========================================================================== periodic evaluation (training)


def ensure_eval_panel(cfg: TrainConfig) -> Panel:
    """The panel of ``cfg.eval``; created (CSPRNG seeds, excluding every existing panel's) if it does not exist
    yet - before training starts, so its seeds are excluded from training like every other panel's."""
    ev = cfg.eval
    if ev.panel.endswith(".json"):  # an explicit path (tests, ad-hoc panels outside eval/panels)
        path = Path(ev.panel)
        name = path.stem
    else:
        name = ev.panel or f"{cfg.run_name}-eval"
        path = PANEL_DIR / f"{name}.json"
    if path.exists():
        return load_panel(path)
    lineups = list(ev.lineups) or [lu for lu, _ in cfg.episodes.lineups]
    ascs = list(ev.ascensions) or [int(a) for a, _ in cfg.episodes.ascensions]
    panel = make_panel(name, ev.panel_seeds, lineups, ascs, exclude=panel_seeds())
    save_panel(panel, path.parent)
    return panel


def eval_main(cfg_d: dict[str, Any], msg_q: Any, stop: Any, train_decisions: Any) -> None:
    """Evaluator process of a training run (``cfg.eval``): plays the panel with the latest checkpoint's weights
    (EMA, greedy by default) on its own ``eval.envs`` hosts, never feeding training. A round starts when (a)
    ``first_after_s`` passed, (b) a checkpoint newer than the last evaluated one exists, (c) ``interval_s``
    passed since the previous round and (d) the evaluator's decisions so far are at most ``max_fraction`` of the
    training decisions. Each result goes to ``eval/results/<panel>/<run>-v<version>-<weights>-<mode>.json`` and,
    summarised, to the supervisor (``eval`` records in metrics.jsonl)."""
    from .sysutil import apply_placement
    cfg = build(TrainConfig, cfg_d)
    ev = cfg.eval
    torch.set_num_threads(1)
    select_device(ev.device)
    apply_placement(ev.priority, "")
    panel = ensure_eval_panel(cfg)
    ckpt = cfg.run_dir / "ckpt" / "latest.pt"
    vocab, catalog = load_vocab(cfg)
    t0 = time.monotonic()
    t_last = -1e18
    last_version = -1
    eval_decisions = 0
    mode: Literal["sample", "greedy"] = "greedy" if ev.temperature <= 0 else "sample"
    while not stop.is_set():
        if stop.wait(2.0):
            break
        now = time.monotonic()
        if now - t0 < ev.first_after_s or now - t_last < ev.interval_s or not ckpt.exists():
            continue
        if eval_decisions > ev.max_fraction * max(1, int(train_decisions.value)):
            continue
        net, tok, version, extra = load_policy_net(ckpt, device=ev.device, weights=ev.weights)
        if version == last_version:
            continue
        tag = f"{cfg.run_name}-v{version}-{ev.weights}-{mode}"
        out_dir = Path(ev.results_dir) if ev.results_dir else RESULT_DIR
        if any(_result_exists(path) for path in _result_paths(out_dir, panel.name, tag)):
            # A restart may encounter an already evaluated version (including an interrupted round).
            # Preserve both files; wait for a different checkpoint instead of overwriting or crashing.
            last_version, t_last = version, time.monotonic()
            continue
        policy = TorchPolicy(net, tok, mode=mode, temperature=ev.temperature if ev.temperature > 0 else 1.0,
                             version=version, use_graphs=ev.device != "cpu")
        hosts = make_hosts(cfg.hosts, ev.envs, seed=(cfg.seed * 100 + 99) * 100 + cfg.run_start,
                           log_dir=cfg.run_dir / "host-logs", name="eval",
                           expected_hashes=(vocab.hash, catalog.hash if catalog is not None else 0)
                           if cfg.hosts.real or cfg.hosts.command else None)
        t_round = time.monotonic()
        try:
            ckpt_rf = extra.get("actor_reset_flags")
            res, path = evaluate(panel, policy, tok, hosts, tag=tag, stop=stop.is_set,
                                 reset_flags=int(ckpt_rf) & ~int(ResetFlag.HIDDEN) if ckpt_rf is not None else None,
                                 max_episode_decisions=ev.max_episode_decisions,
                                 round_budget_s=ev.round_budget_s,
                                 out_dir=out_dir,
                                 policy_info={"kind": "checkpoint", "checkpoint": str(ckpt), "version": version,
                                              "weights": ev.weights, "mode": mode, "temperature": ev.temperature,
                                              "run": cfg.run_name, "periodic": True,
                                              "backend": "real" if cfg.hosts.real or cfg.hosts.command else "fake-subprocess",
                                              "vocab_hash": vocab.hash, "catalog_hash": catalog.hash if catalog is not None else 0},
                                 hosts_info=f"{ev.envs} evaluator hosts of the training run")
        except ResultTagUsed:
            # Another evaluator won the race after the precheck; do not retry or clobber it.
            last_version, t_last = version, time.monotonic()
            continue
        finally:
            policy.close()
            for h in hosts:
                h.close()
        t_last = time.monotonic()
        last_version = version
        eval_decisions += res.decisions
        msg_q.put(("eval", 0, {"panel": panel.name, "version": version, "weights": ev.weights, "mode": mode,
                               "seconds": round(t_last - t_round, 1), "decisions": res.decisions,
                               "episodes": len(res.episodes), "summary": res.summary, "strata": res.strata,
                               "completed_episodes": res.completed_episodes,
                               "expected_episodes": res.expected_episodes,
                               "partial": res.partial, "stop_reason": res.stop_reason,
                               "path": str(path), "eval_decisions_total": eval_decisions,
                               "train_decisions": int(train_decisions.value)}))


def load_result(path: str | Path) -> dict[str, Any]:
    d: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    return d


def load_episodes(path: str | Path) -> list[dict[str, Any]]:
    """Episodes of a result (summary JSON or its ``.episodes.jsonl``)."""
    p = Path(path)
    return list(read_jsonl(p)) if p.suffix == ".jsonl" else load_result(p)["episodes"]


# =========================================================================== CLI


def _fake_hosts(n: int, cfg: FakeHostConfig, seed: int) -> list[Host]:
    return [FakeHost(seed=seed + i, config=cfg) for i in range(n)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="seed panels and checkpoint evaluation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make", help="create a frozen seed panel")
    mk.add_argument("--name", required=True)
    mk.add_argument("--seeds", type=int, required=True)
    mk.add_argument("--lineups", nargs="+", required=True)
    mk.add_argument("--asc", type=int, nargs="+", default=[0])
    mk.add_argument("--rng-seed", type=int, default=None, help="reproducible panel (default: OS CSPRNG)")
    ev = sub.add_parser("eval", help="evaluate a checkpoint (or the uniform policy) on a panel")
    ev.add_argument("--panel", required=True)
    ev.add_argument("--checkpoint", default=None)
    ev.add_argument("--uniform", action="store_true", help="uniformly random legal actions (baseline)")
    ev.add_argument("--weights", choices=("ema", "online"), default="ema")
    ev.add_argument("--temperature", type=float, default=0.0, help="0 = greedy")
    ev.add_argument("--envs", type=int, default=16)
    backend = ev.add_mutually_exclusive_group(required=True)
    backend.add_argument("--real", action="store_true", help="real SpireHost from configured launch spec")
    backend.add_argument("--host-cmd", nargs="+", default=None, help="explicit real SpireHost command line")
    backend.add_argument("--fake", action="store_true", help="fake hosts in-process (diagnostics only)")
    backend.add_argument("--fake-proc", action="store_true", help="fake hosts as subprocesses (diagnostics only)")
    ev.add_argument("--fake-learnable", action="store_true")
    ev.add_argument("--fake-mean-decisions", type=float, default=300.0)
    ev.add_argument("--tag", default=None)
    ev.add_argument("--device", default="cuda")
    ev.add_argument("--max-episode-decisions", type=int, default=0, help="RESET decision cap (0 = host default)")
    ev.add_argument("--round-budget-s", type=float, default=1200.0, help="wall-clock limit; report a partial round")
    ev.add_argument("--mask-reward-relic-before-card", choices=("on", "off"), default=None,
                    help="override tokenizer.mask_reward_relic_before_card for this evaluation "
                         "(default: checkpoint tokenizer setting)")
    cp = sub.add_parser("compare", help="paired McNemar comparison of two results on one panel")
    cp.add_argument("a")
    cp.add_argument("b")
    cp.add_argument("--diagnostic", action="store_true",
                    help="allow deliberate setting differences; mark result as diagnostic, not promotion evidence")
    sp = sub.add_parser("sprt", help="retrospective sequential diagnostic (canonical key order)")
    sp.add_argument("result")
    sp.add_argument("--p0", type=float, required=True)
    sp.add_argument("--p1", type=float, required=True)
    sp.add_argument("--alpha", type=float, default=0.05)
    sp.add_argument("--beta", type=float, default=0.05)
    sp.add_argument("--config", default=None, help="only episodes of this lineup|A<asc>")
    a = ap.parse_args(argv)

    if a.cmd == "make":
        panel = make_panel(a.name, a.seeds, a.lineups, a.asc, rng_seed=a.rng_seed, exclude=panel_seeds())
        print(save_panel(panel))
        return 0
    if a.cmd == "compare":
        try:
            print(json.dumps(compare_results(load_result(a.a), load_result(a.b), diagnostic=a.diagnostic), indent=1))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            cp.error(str(exc))
        return 0
    if a.cmd == "sprt":
        try:
            eps = validate_complete_result(load_result(a.result))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            sp.error(str(exc))
        if a.config:
            eps = [e for e in eps if lineup_key(e["lineup"], e["ascension"]) == a.config]
        if len({lineup_key(e["lineup"], e["ascension"]) for e in eps}) != 1:
            sp.error("SPRT requires one nonempty configuration; choose --config")
        # Independent of concurrent host completion order. This retrospective diagnostic
        # does not establish a prospectively registered sequential stopping rule.
        eps = sorted(eps, key=_pair_key)
        t = SPRT(a.p0, a.p1, a.alpha, a.beta)
        t.run(e["result"] == "win" for e in eps)
        print(json.dumps({**t.as_dict(), "retrospective": True}, indent=1))
        return 0

    real = bool(a.real or a.host_cmd)
    if real and a.fake_learnable:
        ev.error("--fake-learnable is only valid with explicit fake mode")
    panel = load_panel(a.panel)
    eval_reset_flags: int | None = None
    if a.uniform:
        if real:
            spec = real_host_spec()
            vocab = Vocab.load(spec.vocab)
            catalog = Catalog.load(spec.catalog, vocab)
            expected_hashes = (vocab.hash, catalog.hash)
        else:
            vocab = Vocab(make_synthetic_vocab())
            expected_hashes = None
        tok = Tokenizer(vocab)
        policy: Policy = UniformPolicy(0)
        info: dict[str, Any] = {"kind": "uniform"}
        tag = a.tag or "uniform"
    else:
        if a.checkpoint is None:
            ap.error("--checkpoint or --uniform is required")
        net, tok, version, extra = load_policy_net(a.checkpoint, device=a.device, weights=a.weights)
        expected_hashes = (int(extra["vocab_hash"]), int(extra["catalog_hash"])) if real else None
        if a.mask_reward_relic_before_card is not None:
            tok.config = replace(tok.config, mask_reward_relic_before_card=(a.mask_reward_relic_before_card == "on"))
        ckpt_rf = extra.get("actor_reset_flags")
        if ckpt_rf is not None:
            eval_reset_flags = int(ckpt_rf) & ~int(ResetFlag.HIDDEN)
        mode: Literal["sample", "greedy"] = "greedy" if a.temperature <= 0 else "sample"
        policy = TorchPolicy(net, tok, mode=mode, temperature=a.temperature if a.temperature > 0 else 1.0,
                             version=version)
        info = {"kind": "checkpoint", "checkpoint": str(a.checkpoint), "version": version, "weights": a.weights,
                "mode": mode, "temperature": a.temperature, "run": extra.get("run")}
        if eval_reset_flags is not None:
            info["reset_flags"] = eval_reset_flags
        if tok.config.mask_reward_relic_before_card or a.mask_reward_relic_before_card is not None:
            info["mask_reward_relic_before_card"] = tok.config.mask_reward_relic_before_card
        tag = a.tag or f"{extra.get('run')}-v{version}-{a.weights}-{mode}"
    fake = FakeHostConfig(learnable=a.fake_learnable, mean_decisions=a.fake_mean_decisions, hashes=False, abort_prob=0.0)
    if real:
        if expected_hashes is None or not all(expected_hashes):
            ev.error("real hosts require nonzero checkpoint vocab/catalog hashes")
        info.update(backend="real", vocab_hash=expected_hashes[0], catalog_hash=expected_hashes[1])
        hosts = make_hosts(HostSection(real=a.real, command=tuple(a.host_cmd or ())), a.envs, seed=0,
                           log_dir=REPO / "runs" / "host-logs" / "eval", name="eval", expected_hashes=expected_hashes)
        hinfo = " ".join(a.host_cmd) if a.host_cmd else "real SpireHost launch spec"
    elif a.fake_proc:
        info["backend"] = "fake-subprocess"
        hosts = make_hosts(HostSection(fake=fake), a.envs, seed=0, log_dir=REPO / "runs" / "host-logs" / "eval",
                           name="eval")
        hinfo = "fake_spirehost (subprocess)"
    else:
        info["backend"] = "fake-in-process"
        hosts = _fake_hosts(a.envs, fake, 0)
        hinfo = "FakeHost (in-process)"
    try:
        res, path = evaluate(panel, policy, tok, hosts, tag=tag, policy_info=info, hosts_info=hinfo,
                             max_episode_decisions=a.max_episode_decisions, round_budget_s=a.round_budget_s,
                             reset_flags=eval_reset_flags)
    finally:
        for h in hosts:
            h.close()
    print(path)
    print(f"{res.completed_episodes}/{res.expected_episodes} episodes; "
          f"{'partial' if res.partial else 'complete'} ({res.stop_reason})")
    print(json.dumps(res.summary, indent=1))
    if res.partial or res.summary["all"]["failures"]:
        print("evaluation is not eligible for statistical claims (partial or failures)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
