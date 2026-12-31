#!/usr/bin/env python3
"""Offline-review candidate: a separate, locally enrolled A0/A1/A2 pilot worker.

No installation or service activation is part of this file.  V3 remains unchanged.
Training is capped at 600 seconds even after successful receipts (future review).
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import threading
import time

import remote_dispatch as v2
import remote_dispatch_v3 as v3

HOME = Path.home()
ROOT = HOME / "Projects/spirenet-mixed-v4"
PROD = HOME / "Projects/spirenet"
AUDIT = HOME / "Projects/spirenet-audit-check"
SOURCE = AUDIT / "runs/ascension-experiment-v19933"
STATE = HOME / ".local/state/spire-dispatch"
PROFILE = "training-v4-mixed"
BASE = "checkpoint-v22273.pt"
VERSION = 22273
MAX_SECONDS = 600
PANEL_NAMES = {
    "a0": "tyler-ironclad-a0-v01150-validation.json",
    "a12": "tyler-ironclad-a12-dev.json",
}
PANEL_SHAPES = {"a0": (2048, [0]), "a12": (256, [1, 2])}
CHECK = Path(__file__).with_name("remote_training_check_v4.py")
MIX = {"lineups": [["IRONCLAD", 1.0]], "ascensions": [[0, .8], [1, .1], [2, .1]], "lineup_ascensions": []}
SAFE_NAME = re.compile(r"[A-Za-z0-9_-]+\.json\Z")
SEED = re.compile(r"[0123456789ABCDEFGHJKLMNPQRSTUVWXYZ]{12}\Z")


def unique_pairs(items):
    out = {}
    for k, v in items:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out


def read_json(path):
    return json.loads(v3.regular(path).read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)


def valid_id(i):
    return type(i) is int and 0 < i < 2**63


def parse_job(c, now):
    """Distinct, fixed mixed_* commands, only owner, no paths/commits/config supplied."""
    u = c.get("user") or {}
    if (u.get("id") != v2.OWNER_ID or u.get("login") != v2.OWNER or u.get("type") != "User"
            or c.get("author_association") != "OWNER" or c.get("created_at") != c.get("updated_at")
            or not valid_id(c.get("id"))):
        return None
    b = c.get("body") or ""
    if not isinstance(b, str) or not b.startswith(v2.PREFIX) or len(b) > 250:
        return None
    try:
        t = dt.datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))
        if not 0 <= (now - t).total_seconds() <= v2.MAX_AGE:
            return None
        j = json.loads(b[len(v2.PREFIX):], object_pairs_hook=unique_pairs)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    if not isinstance(j, dict):
        return None
    if j in ({"action": "mixed_status"}, {"action": "mixed_preflight"}):
        return j
    if (set(j) == {"action", "seconds"} and j["action"] == "mixed_experiment"
            and type(j["seconds"]) is int and 60 <= j["seconds"] <= MAX_SECONDS):
        return j
    if (set(j) == {"action", "job"} and j["action"] in ("mixed_stop", "mixed_inspect") and valid_id(j["job"])):
        return j
    if (set(j) == {"action", "job", "panel"} and j["action"] == "mixed_evaluate"
            and valid_id(j["job"]) and j["panel"] in tuple(PANEL_NAMES)):
        return j
    return None


def private_dir(path):
    p = v3.directory(path)
    if p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError("private directory required")
    return p


def private_file(path):
    p = v3.regular(path)
    if not stat.S_ISREG(p.stat().st_mode) or p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError("private file required")
    return p


def check_no_inflight(state):
    # V3 receipts are untouched. Inflight means a human must reconcile old work first.
    for name in ("training-v3", PROFILE):
        base = state / name
        if base.is_symlink() or (base.exists() and not base.is_dir()):
            raise ValueError("invalid existing profile")
        marker = base / "inflight.json"
        if marker.exists() or marker.is_symlink():
            raise ValueError("earlier inflight operation requires local review")


def process_active():
    if v2.process_active():
        return True
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = path.read_bytes().split(b"\0")
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if any(b"spire.evalpanel" == a or (Path(os.fsdecode(a)).name in
                ("remote_training_check.py", "remote_training_check_v4.py") and a) for a in args[:4]):
            return True
    return False


def check_source(commit):
    root = v3.directory(ROOT)
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("exact locally reviewed commit required")
    if v2.git(root, "rev-parse", "HEAD") != commit:
        raise ValueError("reviewed worktree changed")
    # Fixed detached worktree only, no branch advancement or unreviewed source overlays.
    if v2.git(root, "branch", "--show-current"):
        raise ValueError("review worktree must be detached")
    subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"], check=True, timeout=15)
    # Refuse nonignored untracked material except the known local data/build areas.
    raw = subprocess.check_output(["git", "-C", str(root), "ls-files", "--others",
                                   "--exclude-standard", "-z"], timeout=15)
    allowed = ("eval/panels/", "host/out/", "host/game/", "host/publicized/", "host/vocab/", "runs/")
    for f in raw.decode("utf-8").split("\0"):
        if f and not (f in ("host/game", "host/publicized") or f.startswith(allowed)):
            raise ValueError("unreviewed untracked source or configuration")
    return root


def asset_manifest(root):
    game = v3.directory(PROD / "host/game")
    if (root / "host/game").resolve(strict=True) != game:
        # Reject arbitrary symlink or separately copied game data; one approved local target only.
        raise ValueError("unexpected game asset location")
    dll = v3.regular(game / "sts2.dll")
    if v2.sha(dll) != "2472b7255d586efbb6c5cf5bc04aa56c8a90cb9bdf783b8bff0485d92beda2ec":
        raise ValueError("wrong pinned game assembly")
    paths = [root / "py/configs/hosts/linux_lowmem.toml"]
    host = v3.directory(root / "host/out/bin/SpireHost/release")
    paths += [host / "SpireHost", host / "SpireHost.dll", host / "vocab/vocab.json",
              host / "vocab/catalog.json"]
    # Pin every generated host release artifact, not just the main executable.
    paths += sorted(p for p in host.rglob("*") if p.is_file() or p.is_symlink())
    files = {}
    for p in set(paths):
        if not p.resolve(strict=True).is_relative_to(root):
            raise ValueError("host artifact outside approved root")
        files[str(p.relative_to(root))] = v2.sha(v3.regular(p))
    # Game bundle dependencies are local-only; assembly identity is necessary, not complete parity proof.
    return {"game_dll": v2.sha(dll), "host_files": files}


def canon(seed):
    if not isinstance(seed, str):
        raise ValueError("non-string seed")
    s = seed.strip().upper().replace("O", "0").replace("I", "1")
    if not SEED.fullmatch(s):
        raise ValueError("invalid panel seed")
    return s


def panel_data(path):
    d = read_json(path)
    seeds = d.get("seeds")
    if (not isinstance(seeds, list) or not seeds
            or len({canon(s) for s in seeds}) != len(seeds) or not isinstance(d.get("name"), str) or not d["name"]
            or not isinstance(d.get("lineups"), list) or not d["lineups"]
            or any(not isinstance(lu, str) or not lu for lu in d["lineups"])
            or len(set(d["lineups"])) != len(d["lineups"])
            or not isinstance(d.get("ascensions"), list) or not d["ascensions"]
            or any(type(a) is not int or not 0 <= a <= 20 for a in d["ascensions"])
            or len(set(d["ascensions"])) != len(d["ascensions"])):
        raise ValueError("malformed/noncanonical panel")
    return d


def panel_snapshot(root):
    """Require exact union of registered panels, plus each individual source directory membership."""
    manifest = {}
    origins = {}
    here = v3.directory(root / "eval/panels")
    # No panel copying/removal in worker; owner stages a private complete union.
    for label, d in (("prod", v3.directory(PROD / "eval/panels")),
                     ("audit", v3.directory(AUDIT / "eval/panels")), ("mixed", here)):
        origins[label] = {}
        for p in sorted(d.glob("*.json")):
            if not SAFE_NAME.fullmatch(p.name):
                raise ValueError("unsafe panel basename")
            panel_data(p)
            sha = v2.sha(p)
            origins[label][p.name] = sha
            if p.name in manifest and manifest[p.name] != sha:
                raise ValueError("different contents for registered panel name")
            manifest[p.name] = sha
    for name, sha in manifest.items():
        if v2.sha(v3.regular(here / name)) != sha:
            raise ValueError("registered panel not copied byte-identically")
    for key, name in PANEL_NAMES.items():
        if name not in manifest:
            raise ValueError("required owner dev panel absent")
        panel = panel_data(here / name)
        n, ascs = PANEL_SHAPES[key]
        if panel["name"] != Path(name).stem or len(panel["seeds"]) != n or panel["ascensions"] != ascs or panel["lineups"] != ["IRONCLAD"]:
            raise ValueError("required owner dev panel shape changed")
    return manifest, origins


def panel_manifest(root):
    return panel_snapshot(root)[0]


def config_allowed(c, panels, root):
    if any(v for k, v in c.items() if k.startswith("migrate_") or k in ("rules_free", "reset_seat_symmetry_optimizer")):
        raise ValueError("migration flags not permitted")
    if c.get("resume_from") or c.get("max_updates") is not None or c.get("learner", {}).get("allow_ppo_config_change"):
        raise ValueError("resume/config override or update cap forbidden")
    e = c.get("episodes", {})
    if (e.get("seeds") not in ("rng", "csprng") or any(e.get(k) != v for k, v in MIX.items())):
        raise ValueError("requires fixed 80/10/10 Ironclad and explicit empty overrides")
    if c.get("required_eval_panels") != sorted(panels):
        raise ValueError("complete pinned exclusion manifest required")
    if c.get("sampling_file") != "sampling.json" or c.get("run_root") != str(root / "runs"):
        raise ValueError("unexpected sampling or run location")
    h = c.get("hosts", {})
    if (h.get("real") is not True or h.get("real_config") != "configs/hosts/linux_lowmem.toml"
            or h.get("command") or h.get("extra_args")):
        raise ValueError("requires pinned low-memory real host")
    if c.get("vocab") != "host" or c.get("catalog") != "host":
        raise ValueError("requires host-pinned resources")
    if type(c.get("duration_s")) is not int or not 60 <= c["duration_s"] <= MAX_SECONDS:
        raise ValueError("pilot duration bound")
    if c.get("actor", {}).get("reset_flags") != 795:
        raise ValueError("reviewed observation setting differs")


def source_config(root, panels):
    source = v3.directory(SOURCE)
    v3.last_event(source)
    c = read_json(source / "config.json")
    if c.get("run_name") != SOURCE.name:
        raise ValueError("unexpected saved source run name")
    # Preserve the model/rewards/PPO etc from the source run. Only fixed operational fields change.
    c.update(run_name="mixed-v4-baseline-template", run_root=str(root / "runs"), duration_s=MAX_SECONDS,
             run_start=0, required_eval_panels=sorted(panels), sampling_file="sampling.json")
    # Historical runs may have allowed a one-off PPO config change. Never carry
    # that permission into the new strict profile: the checkpoint/config match
    # and actual strict optimizer restore are independently checked by CHECK.
    learner = c.get("learner", {})
    if not isinstance(learner, dict) or type(learner.get("allow_ppo_config_change", False)) is not bool:
        raise ValueError("invalid historical PPO override flag")
    if learner.get("allow_ppo_config_change") is True:
        learner["allow_ppo_config_change"] = False
    if c.get("episodes", {}).get("lineup_ascensions", []) != []:
        raise ValueError("source had per-lineup overrides")
    # Saved config may omit default empty overrides, but must already be the intended mix.
    c["episodes"]["lineup_ascensions"] = []
    c["episodes"].setdefault("seeds", "rng")
    # Relative, locally pinned config from the identical reviewed worktree/game.
    previous_spec = c.get("hosts", {}).get("real_config")
    if previous_spec != "configs/hosts/linux_lowmem.toml":
        raise ValueError("source host spec not the reviewed low-memory profile")
    config_allowed(c, panels, root)
    return c


def invoke(root, config, ckpt, result, *, panel=None, tag=None, stop=None, log=None):
    mode = "eval" if panel else "check"
    cmd = [sys.executable, "-B", str(CHECK), mode, "--root", str(root), "--config", str(config),
           "--checkpoint", str(ckpt), "--result", str(result)]
    if panel:
        cmd += ["--panel", str(panel), "--tag", tag, "--stop-file", str(stop)]
    if log is not None:
        return subprocess.Popen(cmd, cwd=root / "py", stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, env=v3.clean_env())
    subprocess.run(cmd, cwd=root / "py", stdin=subprocess.DEVNULL, check=True,
                   env=v3.clean_env(), timeout=180)
    return read_json(result)


def resources(root, profile):
    if shutil.disk_usage(root).free < 10 * 1024**3:
        raise ValueError("low disk space")
    m = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.M)
    if not m or int(m[1]) * 1024 < 10 * 1024**3:
        raise ValueError("low RAM")
    v2.temperatures(profile)
    v3.gpu_check(root)


def enroll(state, commit, expected_sha, publish_aggregate):
    check_no_inflight(state)
    if process_active():
        raise ValueError("trainer/evaluator/host active")
    root = check_source(commit)
    v3.directory(root / "runs")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        raise ValueError("exact locally recorded checkpoint fingerprint required")
    ck = v3.regular(v3.directory(SOURCE / "ckpt") / BASE)
    if v2.sha(ck) != expected_sha:
        raise ValueError("source checkpoint differs from reviewed fingerprint")
    panels, panel_origins = panel_snapshot(root)
    assets = asset_manifest(root)
    c = source_config(root, panels)
    dest = state / PROFILE
    if dest.exists() or dest.is_symlink():
        raise ValueError("mixed profile already exists")
    if list(state.glob(f"{PROFILE}-enroll-*")):
        raise ValueError("prior incomplete enrollment requires local review")
    private = state / f"{PROFILE}-enroll-{time.time_ns()}"
    private.mkdir(mode=0o700)
    cfg = private / "config.json"
    v3.private_json(cfg, c)
    baseline = private / "baseline.pt"
    with ck.open("rb") as inp, baseline.open("xb") as out:
        shutil.copyfileobj(inp, out)
        out.flush()
        os.fsync(out.fileno())
    if v2.sha(baseline) != expected_sha or v2.sha(ck) != expected_sha:
        raise ValueError("checkpoint changed during copy")
    baseline.chmod(0o400)
    p = {"commit": commit, "assets": assets, "panels": panels, "panel_origins": panel_origins, "baseline_sha": expected_sha,
         "config_sha": v2.sha(cfg), "sensors": v3.hardware_sensors(), "publish_aggregate": bool(publish_aggregate)}
    resources(root, p)
    summary = invoke(root, cfg, baseline, private / "baseline-check.json")
    if summary.get("version") != VERSION or summary.get("reset_flags") != 795:
        raise ValueError("wrong checkpoint version or RESET settings")
    p["hashes"] = {k: summary[k] for k in ("vocab_hash", "catalog_hash")}
    v3.boot_check(root, summary)
    if process_active() or check_source(commit) != root or panel_snapshot(root) != (panels, panel_origins) or asset_manifest(root) != assets:
        raise ValueError("enrollment changed during preflight")
    v3.private_json(private / "profile.json", p)
    private.rename(dest)
    print("Local mixed pilot profile enrolled. No training launched.")


def profile_files(state, *, allow_inflight=False):
    if not allow_inflight:
        check_no_inflight(state)
    private = private_dir(state / PROFILE)
    p = read_json(private_file(private / "profile.json"))
    root = check_source(p["commit"])
    if panel_snapshot(root) != (p["panels"], p["panel_origins"]) or asset_manifest(root) != p["assets"]:
        raise ValueError("pinned resources changed")
    cfg, baseline = private_file(private / "config.json"), private_file(private / "baseline.pt")
    if (v2.sha(cfg) != p["config_sha"] or v2.sha(baseline) != p["baseline_sha"]
            or v2.sha(v3.regular(SOURCE / "ckpt" / BASE)) != p["baseline_sha"]):
        raise ValueError("pinned profile data changed")
    c = read_json(cfg)
    config_allowed(c, p["panels"], root)
    return root, private, p, cfg, baseline


def preflight(state, job_id):
    root, private, p, cfg, baseline = profile_files(state)
    if process_active():
        raise ValueError("trainer/evaluator/host active")
    resources(root, p)
    s = invoke(root, cfg, baseline, private / f"preflight-{job_id}.json")
    if s.get("version") != VERSION or any(s.get(k) != v for k, v in p["hashes"].items()):
        raise ValueError("baseline preflight identity differs")
    v3.boot_check(root, s)
    return root, private, p, cfg, baseline, s


def sampling_ok(data, *, active=False):
    if not isinstance(data, dict) or any(data.get(k) != v for k, v in MIX.items()):
        return False
    return not active or data.get("effective_lineup_ascensions") == [["IRONCLAD", MIX["ascensions"]]]


def prepare(state, job, job_id):
    if not valid_id(job_id):
        raise ValueError("invalid job id")
    root, private, p, cfg, baseline, s = preflight(state, job_id)
    if job["action"] == "mixed_experiment":
        secs = job["seconds"]
        if type(secs) is not int or not 60 <= secs <= MAX_SECONDS:
            raise ValueError("pilot-only duration")
        run = root / "runs" / f"mixed-dispatch-{job_id}"
        if run.exists() or run.is_symlink():
            raise ValueError("output run exists")
        c = read_json(cfg)
        c.update(run_name=run.name, seed=job_id % (2**31 - 1), duration_s=secs)
        config_allowed(c, p["panels"], root)
        newcfg = private / f"config-{job_id}.json"
        v3.private_json(newcfg, c)
        if process_active():
            raise ValueError("other runtime detected")
        v2.temperatures(p)
        # Let audited trainer create empty destination. STOP watchdog grants a brief creation grace.
        v3.private_json(private / "inflight.json", {"job": job_id, "kind": "experiment"})
        log = (private / f"log-{job_id}.txt").open("xb")
        try:
            proc = subprocess.Popen([sys.executable, "-B", "-m", "spire.train", "--config", str(newcfg),
                                     "--resume", "--resume-from", str(baseline), "--duration", str(secs)],
                                    cwd=root / "py", env=v3.clean_env(), stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT)
        finally:
            log.close()
        return dict(id=job_id, kind="experiment", proc=proc, root=root, private=private, p=p, config=newcfg,
                    run=run, stop=run / "STOP", before=s, started=time.monotonic(), deadline=time.monotonic()+secs+120,
                    seconds=secs)
    if job["action"] == "mixed_evaluate":
        rid, pname = job["job"], job["panel"]
        if not valid_id(rid) or pname not in PANEL_NAMES:
            raise ValueError("invalid evaluation target")
        run = v3.directory(root / "runs" / f"mixed-dispatch-{rid}")
        receipt = read_json(private_file(private / f"verified-{rid}.json"))
        ckpt = v3.regular(v3.directory(run / "ckpt") / "latest.pt")
        if v2.sha(ckpt) != receipt["sha"]:
            raise ValueError("pilot checkpoint changed")
        v3.last_event(run)
        stop = private / f"stop-{job_id}"
        if stop.exists() or stop.is_symlink():
            raise ValueError("stop already exists")
        if process_active():
            raise ValueError("other runtime detected")
        v2.temperatures(p)
        v3.private_json(private / "inflight.json", {"job": job_id, "kind": "evaluate"})
        with (private / f"log-{job_id}.txt").open("xb") as log:
            proc = invoke(root, cfg, ckpt, private / f"eval-{job_id}.json", panel=root / "eval/panels" / PANEL_NAMES[pname],
                          tag=f"mixed-dispatch-eval-{job_id}", stop=stop, log=log)
        return dict(id=job_id, kind="evaluate", proc=proc, root=root, private=private, p=p, stop=stop,
                    source=rid, panel=pname, source_sha=receipt["sha"], source_version=receipt["version"],
                    started=time.monotonic(), deadline=time.monotonic()+1920)
    raise ValueError("unsupported operation")


def request_stop(a, reason="remote"):
    # Fault takes precedence over a normal STOP request and remains latched.
    if reason != "remote":
        a["safety_fault"] = True
    if not a.get("stop_requested"):
        a["stop_reason"] = reason
    a["stop_requested"] = True
    # Trainer creates its empty run only after preflight. Never create the run ourselves.
    if not a["stop"].parent.is_dir():
        return
    v3.directory(a["stop"].parent)
    if a["stop"].exists() and not stat.S_ISREG(a["stop"].lstat().st_mode):
        raise ValueError("STOP must be regular")
    fd = os.open(a["stop"], os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("STOP must be regular")
    finally:
        os.close(fd)


def sample_monitor(a):
    if a["kind"] != "experiment":
        return
    run = a["run"]
    # Allow initial CPU/model startup. Any published incompatible setting triggers STOP.
    for f, active in (("sampling.json", False), ("sampling.active.json", True)):
        p = run / f
        if p.exists() or p.is_symlink():
            data = read_json(p)
            if not sampling_ok(data, active=active):
                raise ValueError("sampling settings changed")
            a.setdefault("sampling_seen", set()).add(f)
            if active and data.get("version") != 1:
                raise ValueError("sampling changed during fixed pilot")
        elif f in a.get("sampling_seen", ()) or time.monotonic() > a["started"] + 120:
            raise ValueError("sampling telemetry missing")


def monitor_tick(a, shutdown):
    try:
        v2.temperatures(a["p"])
        if panel_snapshot(a["root"]) != (a["p"]["panels"], a["p"]["panel_origins"]):
            raise ValueError("registered panel manifest changed")
        sample_monitor(a)
        if shutdown.is_set():
            request_stop(a, "shutdown")
        elif time.monotonic() > a["deadline"]:
            request_stop(a, "deadline")
        elif a.get("stop_requested"):
            request_stop(a, a.get("stop_reason", "remote"))
    except Exception:
        a["safety_fault"] = True
        try:
            request_stop(a, "fault")
        except Exception as exc:
            print("STOP failed; inflight retained; local intervention required", type(exc).__name__, file=sys.stderr)


def watchdog(a, shutdown):
    while a["proc"].poll() is None:
        monitor_tick(a, shutdown)
        time.sleep(2)


def verify_episodes(run, root, panels):
    excluded = set()
    for name in panels:
        excluded.update(canon(s) for s in panel_data(root / "eval/panels" / name)["seeds"])
    counts = {0: 0, 1: 0, 2: 0}
    for raw in v3.regular(run / "episodes.jsonl").read_text(encoding="utf-8").splitlines():
        e = json.loads(raw)
        if (e.get("lineup") != "IRONCLAD" or type(e.get("ascension")) is not int or e["ascension"] not in counts
                or canon(e["seed"]) in excluded):
            raise ValueError("unexpected episode or evaluation seed exposure")
        if e.get("result") in ("win", "loss"):
            counts[e["ascension"]] += 1
        elif e.get("result") != "shutdown":
            raise ValueError("unexpected episode failure")
    if not all(counts.values()):
        raise ValueError("not all ascensions observed; pilot requires local review")
    return counts


def finish(state, a):
    if a["proc"].returncode != 0 or a.get("safety_fault") or process_active() or time.monotonic() > a["deadline"]:
        raise ValueError("process or safety failure; no receipt")
    root, private, p, cfg, baseline = profile_files(state, allow_inflight=True)
    if a["root"] != root or a["private"] != private or a["p"] != p:
        raise ValueError("profile changed mid-job")
    if a["kind"] == "evaluate":
        r = read_json(private_file(private / f"eval-{a['id']}.json"))
        ckpt = v3.regular(root / "runs" / f"mixed-dispatch-{a['source']}" / "ckpt" / "latest.pt")
        if v2.sha(ckpt) != a["source_sha"]:
            raise ValueError("evaluation source changed")
        n, ascs = PANEL_SHAPES[a["panel"]]
        wanted = n * len(ascs)
        if (r.get("partial") is not False or r.get("stop_reason") != "complete" or r.get("completed") != wanted
                or r.get("expected") != wanted or r.get("strict_verified") is not True
                or r.get("checkpoint_sha") != a["source_sha"] or r.get("version") != a["source_version"]
                or r.get("panel_sha") != p["panels"][PANEL_NAMES[a["panel"]]]
                or r.get("reset_flags") != 795 or any(r.get(k) != value for k, value in p["hashes"].items())):
            raise ValueError("evaluation incomplete or unverified")
        v3.private_json(private / f"eval-verified-{a['id']}.json", {"source": a["source"], "panel": a["panel"],
                        "version": a["source_version"], "sha": a["source_sha"]})
        return "mixed real development evaluation verified; private results retained"
    run = a["run"]
    sample_monitor(a)
    if not (sampling_ok(read_json(run / "sampling.json")) and sampling_ok(read_json(run / "sampling.active.json"), active=True)):
        raise ValueError("sampling not verified")
    event = v3.last_event(run)
    reason = event.get("reason")
    if reason not in ("duration", "stop_file"):
        raise ValueError("unexpected trainer stop reason")
    if (reason == "stop_file") != bool(a.get("stop_requested")):
        raise ValueError("STOP attribution mismatch")
    counts = verify_episodes(run, root, p["panels"])
    ckpt = v3.regular(v3.directory(run / "ckpt") / "latest.pt")
    summary = invoke(root, a["config"], ckpt, private / f"after-{a['id']}.json")
    if any(summary[k] <= a["before"][k] for k in ("version", "updates", "samples_seen")):
        raise ValueError("checkpoint progress missing")
    if summary.get("reset_flags") != 795 or any(summary.get(k) != v for k,v in p["hashes"].items()):
        raise ValueError("checkpoint lineage settings changed")
    v3.private_json(private / f"verified-{a['id']}.json", {"sha": v2.sha(ckpt), "version": summary["version"],
                    "reason": reason, "episode_counts": counts})
    outcome = "mixed pilot stopped cleanly; new checkpoint verified; source preserved; no production promotion"
    if p.get("publish_aggregate"):
        outcome += f"; version {summary['version']}; samples {summary['samples_seen']}"
    return outcome


def serve(state, pr):
    check_no_inflight(state)
    profile_files(state)
    if process_active():
        raise ValueError("trainer/evaluator/host active")
    user = v2.gh("user")
    if user.get("id") != v2.OWNER_ID or user.get("login") != v2.OWNER:
        raise ValueError("unexpected queue identity")
    db_path = private_file(state / f"pr-{pr}.sqlite")
    shutdown = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: shutdown.set())
    with sqlite3.connect(f"file:{db_path}?mode=rw", uri=True) as db:
        if not db.execute("SELECT id FROM training_initialized").fetchone():
            raise ValueError("V3 replay ledger not initialized")
        db.execute("SELECT id FROM seen LIMIT 1").fetchone()
        # Fail-safe reboot behavior: discard already visible mixed requests on every worker startup;
        # owner must publish a fresh command after readiness. Never start queued prior work on reboot.
        now = dt.datetime.now(dt.timezone.utc)
        with db:
            for c in v2.comments(pr):
                if parse_job(c, now):
                    db.execute("INSERT OR IGNORE INTO seen(id) VALUES (?)", (c["id"],))
        print("Mixed worker ready; no automatic launch", flush=True)
        active = None
        while not shutdown.is_set() or active:
            if active and active["proc"].poll() is not None:
                active["thread"].join(timeout=5)
                if shutdown.is_set():
                    active["safety_fault"] = True
                try:
                    if active["thread"].is_alive():
                        raise ValueError("watchdog did not terminate")
                    result = finish(state, active)
                    (active["private"] / "inflight.json").unlink()
                except Exception as e:
                    print("Final verification failed:", type(e).__name__, file=sys.stderr)
                    result = "mixed job ended; final verification failed; inflight retained for local review"
                v3.report(pr, active["id"], result)
                active = None
            if shutdown.is_set():
                if active:
                    try:
                        request_stop(active, "shutdown")
                    except Exception:
                        active["safety_fault"] = True
                time.sleep(1)
                continue
            try:
                comments = v2.comments(pr)
            except Exception:
                time.sleep(5)
                continue
            for c in comments:
                j = parse_job(c, dt.datetime.now(dt.timezone.utc))
                if not j or not v2.claim(db, c["id"]):
                    continue
                jid, action = c["id"], j["action"]
                try:
                    if action == "mixed_status":
                        result = "mixed worker V4 pilot-only; " + ("managed job active" if active else
                            "other runtime detected" if process_active() else "no runtime detected")
                    elif action == "mixed_stop":
                        if not active or active["id"] != j["job"]:
                            raise ValueError("no matching managed job")
                        request_stop(active)
                        result = "STOP requested for exact mixed job"
                    elif active or process_active():
                        raise ValueError("runtime active")
                    elif action == "mixed_preflight":
                        preflight(state, jid)
                        result = "mixed pilot preflight passed"
                    elif action == "mixed_inspect":
                        receipt = read_json(private_file(state / PROFILE / f"verified-{j['job']}.json"))
                        result = "private verified pilot receipt exists"
                    else:
                        active = prepare(state, j, jid)
                        thread = threading.Thread(target=watchdog, args=(active, shutdown), daemon=True)
                        active["thread"] = thread
                        thread.start()
                        result = "bounded mixed job started; watchdog active"
                except Exception as e:
                    print("Mixed request refused:", type(e).__name__, file=sys.stderr)
                    result = "failed closed; local review required"
                v3.report(pr, jid, result)
            time.sleep(3 if active else 10)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--enroll", action="store_true")
    mode.add_argument("--serve", action="store_true")
    ap.add_argument("--reviewed-commit")
    ap.add_argument("--checkpoint-sha")
    ap.add_argument("--publish-aggregate", action="store_true")
    a = ap.parse_args()
    os.umask(0o077)
    if os.getuid() == 0:
        raise ValueError("do not run as root")
    state = private_dir(STATE)  # existing V3 state only; no creation or alternate ledger
    lock_path = state / "worker.lock"
    fd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "r+b") as lock:
        st = os.fstat(lock.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("unsafe existing queue lock")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.enroll:
            if not a.reviewed_commit or not a.checkpoint_sha:
                ap.error("local enrollment requires explicit reviewed commit and checkpoint fingerprint")
            enroll(state, a.reviewed_commit, a.checkpoint_sha, a.publish_aggregate)
        else:
            if a.reviewed_commit or a.checkpoint_sha or a.publish_aggregate:
                ap.error("enrollment arguments prohibited for serve")
            serve(state, 2)


if __name__ == "__main__":
    main()
