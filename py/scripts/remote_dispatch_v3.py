#!/usr/bin/env python3
"""Scoped remote training pilot. Requires local, explicit profile authorization."""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import threading

import remote_dispatch as v2

ROOT = Path.home() / "Projects/spirenet"
BASE_RUN = "tyler-ironclad-main-v16074"
PANEL = "tyler-ironclad-a0-v01150-dev"
STATE = Path.home() / ".local/state/spire-dispatch"
CHECK = Path(__file__).with_name("remote_training_check.py")
# Long runs are capped at eight hours and require two short pilots plus evaluation.
MAX_SECONDS = 28800
PILOT_SECONDS = 600


def parse_job(c, now):
    ordinary = v2.parse_job(c, now)
    if ordinary is not None:
        # V2 resume is intentionally not used: v3 starts isolated output runs.
        return ordinary if ordinary["action"] != "resume" else None
    u = c.get("user") or {}
    if (u.get("id") != v2.OWNER_ID or u.get("login") != v2.OWNER
            or u.get("type") != "User" or c.get("author_association") != "OWNER"
            or c.get("created_at") != c.get("updated_at")):
        return None
    b = c.get("body") or ""
    if not b.startswith(v2.PREFIX) or len(b) > 250:
        return None
    def pairs(items):
        d = {}
        for k, value in items:
            if k in d:
                raise ValueError("duplicate field")
            d[k] = value
        return d
    try:
        age = (now - dt.datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))).total_seconds()
        j = json.loads(b[len(v2.PREFIX):], object_pairs_hook=pairs)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    if not 0 <= age <= v2.MAX_AGE or not isinstance(j, dict):
        return None
    if j in ({"action": "inspect"}, {"action": "preflight"}, {"action": "authorize"}):
        return j
    if (set(j) == {"action", "job"} and j["action"] == "inspect"
            and type(j["job"]) is int and 0 < j["job"] < 2**63):
        return j
    if (set(j) in ({"action", "seconds"}, {"action", "seconds", "source"})
            and j["action"] == "experiment" and type(j["seconds"]) is int
            and 60 <= j["seconds"] <= MAX_SECONDS):
        source = j.get("source", "baseline")
        if source == "baseline" or (type(source) is int and 0 < source < 2**63):
            return j
    if (set(j) == {"action", "job"} and j["action"] in ("stop", "evaluate")
            and type(j["job"]) is int and 0 < j["job"] < 2**63):
        return j
    return None


def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
        raise ValueError("required regular nonempty file missing")
    return path


def directory(path):
    if path.is_symlink() or not path.is_dir() or path.resolve() != path.absolute():
        raise ValueError("unexpected directory")
    return path


def private_json(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2)
        f.flush()
        os.fsync(f.fileno())


def last_event(run):
    p = regular(run / "metrics.jsonl")
    with p.open("rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell()-262144))
        rows = f.read().splitlines()
    if not rows:
        raise ValueError("metrics empty")
    last = json.loads(rows[-1])
    if last.get("kind") != "event" or last.get("what") != "stop" or last.get("code") != 0:
        raise ValueError("clean training stop not confirmed")
    return last


def hardware_sensors():
    # Select only the uniquely identifiable discrete AMD card using VRAM and hwmon.
    candidates = []
    for d in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (d / "name").read_text().strip() != "amdgpu":
                continue
            if int((d / "device/mem_info_vram_total").read_text()) < 14 * 1024**3:
                continue
            candidates.append(d)
        except (OSError, ValueError):
            continue
    if len(candidates) != 1:
        raise ValueError("unique discrete AMD GPU hwmon not found")
    d = candidates[0]
    sensors = []
    # Conservative project policy, not hardware manufacturer limits.
    thresholds = {"edge": 80, "junction": 95, "mem": 90, "memory": 90}
    for p in sorted(d.glob("temp*_input")):
        label_path = p.with_name(p.name.replace("_input", "_label"))
        if not label_path.is_file():
            continue
        label = label_path.read_text().strip()
        if label.lower() not in thresholds:
            continue
        limit = thresholds[label.lower()]
        crit = p.with_name(p.name.replace("_input", "_crit"))
        if crit.is_file():
            limit = min(limit, int(crit.read_text()) / 1000 - 5)
        # Device path uses stable PCI parent (hwmon number may change on reboot).
        sensors.append({"path": str(p), "driver": "amdgpu", "label": label,
                        "device_path": str(d.resolve()), "max_c": limit})
    if not {"edge", "junction"} <= {s["label"].lower() for s in sensors}:
        raise ValueError("edge and junction sensors required")
    return sensors


def clean_env():
    e = {k: v for k, v in os.environ.items()
         if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "USER", "LOGNAME", "XDG_RUNTIME_DIR", "DOTNET_ROOT")}
    e["HIP_VISIBLE_DEVICES"] = "0"
    return e


def hash_files(root):
    host = root / "host/out/bin/SpireHost/release"
    required = [root / "host/game/sts2.dll", host / "SpireHost",
                host / "SpireHost.dll", host / "vocab/vocab.json", host / "vocab/catalog.json"]
    files = set(required) | set(host.glob("SpireHost*.dll"))
    return {str(f.relative_to(root)): v2.sha(regular(f)) for f in sorted(files)}


def config_allowed(c):
    if any(v for k, v in c.items() if k.startswith("migrate_") or k in ("rules_free", "reset_seat_symmetry_optimizer")):
        raise ValueError("migration flags not permitted")
    if c.get("resume_from") or c.get("max_updates") is not None:
        raise ValueError("unexpected saved resume/update limit")
    if c.get("run_name") != BASE_RUN:
        raise ValueError("unexpected baseline run")
    if c.get("sampling_file", "sampling.json") != "sampling.json":
        raise ValueError("custom sampling file not permitted for pilot")


def invoke_check(root, config, ckpt, result, *, mode="check", panel=None, tag=None, stop_file=None, log=None):
    cmd = [sys.executable, "-B", str(CHECK), mode, "--root", str(root), "--config", str(config),
           "--checkpoint", str(ckpt), "--result", str(result)]
    if mode == "eval":
        cmd += ["--panel", str(panel), "--tag", tag, "--stop-file", str(stop_file)]
    if log is None:
        subprocess.run(cmd, cwd=root / "py", env=clean_env(), check=True, timeout=120)
        return json.loads(result.read_text())
    return subprocess.Popen(cmd, cwd=root / "py", env=clean_env(), stdin=subprocess.DEVNULL,
                            stdout=log, stderr=subprocess.STDOUT)


def gpu_check(root):
    subprocess.run([sys.executable, "-B", "-c",
                    "import torch; assert torch.version.hip and torch.cuda.is_available(); "
                    "assert '9070' in torch.cuda.get_device_name(0); "
                    "assert torch.cuda.mem_get_info(0)[0] >= 8 * 1024**3"],
                   cwd=root / "py", env=clean_env(), check=True, timeout=90)


def boot_check(root, summary):
    exe = root / "host/out/bin/SpireHost/release/SpireHost"
    env = clean_env()
    env["SPIREHOST_GAME_DIR"] = str(root / "host/game")
    result = subprocess.run([str(exe), "--boot"], cwd=root / "py", env=env,
                            capture_output=True, text=True, check=True, timeout=90)
    lines = result.stdout.splitlines()
    obj = next((json.loads("\n".join(lines[i:])) for i, l in enumerate(lines) if l.strip() == "{"), None)
    if not obj or obj.get("kind") != "boot" or obj.get("game_errors") != 0:
        raise ValueError("real host boot not verified")
    if obj.get("sts2_sha256") != "2472b7255d586efbb6c5cf5bc04aa56c8a90cb9bdf783b8bff0485d92beda2ec":
        raise ValueError("wrong game build")
    for name in ("vocab", "catalog"):
        if int(obj[name + "_hash_hex"], 16) != summary[name + "_hash"] & 0xffffffff:
            raise ValueError("host checkpoint hash mismatch")


def authorize(state, publish_aggregate=False):
    if v2.process_active():
        raise ValueError("trainer or host active")
    root = directory(ROOT)
    if v2.git(root, "branch", "--show-current") != v2.DEPLOY_BRANCH:
        raise ValueError("wrong branch")
    subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"], check=True)
    run = directory(root / "runs" / BASE_RUN)
    last_event(run)
    ckpt = regular(directory(run / "ckpt") / "latest.pt")
    conf = regular(run / "config.json")
    c = json.loads(conf.read_text())
    config_allowed(c)
    sensors = hardware_sensors()
    v2.temperatures({"sensors": sensors})
    gpu_check(root)
    panel = regular(root / "eval/panels" / (PANEL + ".json"))
    destination = state / "training-v3"
    if destination.exists() or destination.is_symlink():
        raise ValueError("profile already exists; not replacing")
    if shutil.disk_usage(state).free < 10*1024**3:
        raise ValueError("low disk space")
    # Failed attempts stay private for inspection; a complete profile is atomically published.
    attempts = list(state.glob("training-v3-enroll-*"))
    if len(attempts) >= 3:
        raise ValueError("three failed profile enrollment attempts; local review required")
    private = state / f"training-v3-enroll-{time.time_ns()}"
    private.mkdir(mode=0o700, exist_ok=False)
    config = private / "config.json"
    private_json(config, c)
    backup = private / "baseline.pt"
    with ckpt.open("rb") as src, backup.open("xb") as dst:
        shutil.copyfileobj(src, dst)
        dst.flush()
        os.fsync(dst.fileno())
    original = v2.sha(ckpt)
    if v2.sha(backup) != original:
        raise ValueError("baseline copy changed")
    backup.chmod(0o400)
    summary = invoke_check(root, config, backup, private / "baseline-check.json")
    boot_check(root, summary)
    if v2.process_active():
        raise ValueError("other trainer or host active")
    # Pin the actual host launch spec as well as host assets.
    spec = c.get("hosts", {}).get("real_config") or "configs/real_host.toml"
    spec = Path(str(spec).replace("{repo}", str(root)))
    if not spec.is_absolute():
        spec = root / "py" / spec
    spec = spec.resolve(strict=True)
    if not spec.is_relative_to(root / "py/configs"):
        raise ValueError("host spec outside approved project")
    files = hash_files(root)
    files[str(spec.relative_to(root))] = v2.sha(regular(spec))
    profile = {"commit": v2.git(root, "rev-parse", "HEAD"), "config_sha": v2.sha(config),
               "baseline_sha": original, "panel_sha": v2.sha(panel), "files": files,
               "sensors": sensors, "max_seconds": MAX_SECONDS, "publish_aggregate": bool(publish_aggregate)}
    private_json(private / "profile.json", profile)
    private.rename(destination)
    print("Local profile authorized; immutable baseline copied and verified. Existing STOP preserved.")


def read_profile(state):
    private = directory(state / "training-v3")
    p = regular(private / "profile.json")
    if p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError("private profile required")
    return private, json.loads(p.read_text())


def checks(state):
    private, p = read_profile(state)
    if (private / "inflight.json").exists() or (private / "inflight.json").is_symlink():
        raise ValueError("unresolved earlier managed operation; local review required")
    root = directory(ROOT)
    head = v2.git(root, "rev-parse", "HEAD")
    if v2.git(root, "branch", "--show-current") != v2.DEPLOY_BRANCH:
        raise ValueError("approved training branch changed")
    if head != p["commit"]:
        v2.project_git(root, "merge-base", "--is-ancestor", p["commit"], head)
        v2.deployment_paths(v2.project_git(root, "diff", "--raw", "--no-renames", "-z", p["commit"], head))
    subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"], check=True)
    if v2.process_active():
        raise ValueError("trainer or host active")
    if not 60 <= p["max_seconds"] <= MAX_SECONDS:
        raise ValueError("invalid authorized duration")
    for path, expected in p["files"].items():
        f = root / path
        if not f.resolve().is_relative_to(root) or v2.sha(regular(f)) != expected:
            raise ValueError("approved artifact changed")
    config = regular(private / "config.json")
    baseline = regular(private / "baseline.pt")
    panel = regular(root / "eval/panels" / (PANEL + ".json"))
    if any(v2.sha(f) != p[k] for f, k in ((config, "config_sha"), (baseline, "baseline_sha"), (panel, "panel_sha"))):
        raise ValueError("approved profile data changed")
    if shutil.disk_usage(root).free < 10 * 1024**3:
        raise ValueError("low disk space")
    m = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.M)
    if not m or int(m[1])*1024 < 10*1024**3:
        raise ValueError("low RAM")
    v2.temperatures(p)
    gpu_check(root)
    return root, private, p, config, baseline, panel


def prepare(state, job, job_id):
    root, private, p, config, baseline, panel = checks(state)
    log = private / f"job-{job_id}.log"
    if job["action"] == "experiment":
        if job["seconds"] > p["max_seconds"]:
            raise ValueError("duration exceeds authorized bound")
        if job["seconds"] > PILOT_SECONDS and not all(
                (private / name).is_file() for name in ("pilot-duration", "pilot-stop", "pilot-eval")):
            raise ValueError("both short duration and graceful stop pilots and real evaluation must pass first")
        source = job.get("source", "baseline")
        if source != "baseline":
            src_run = directory(root / "runs" / f"dispatch-{source}")
            last_event(src_run)
            receipt = json.loads(regular(private / f"verified-{source}.json").read_text())
            src = regular(directory(src_run / "ckpt") / "latest.pt")
            if v2.sha(src) != receipt["sha"]:
                raise ValueError("selected source changed")
            baseline = private / f"source-{job_id}.pt"
            with src.open("rb") as inp, baseline.open("xb") as out:
                shutil.copyfileobj(inp, out)
                out.flush()
                os.fsync(out.fileno())
            if v2.sha(baseline) != receipt["sha"] or v2.sha(src) != receipt["sha"]:
                raise ValueError("source copy mismatch")
        run = root / "runs" / f"dispatch-{job_id}"
        directory(root / "runs")
        if run.exists() or run.is_symlink():
            raise ValueError("run directory already exists")
        c = json.loads(config.read_text())
        config_allowed(c)
        c.update(run_name=run.name, run_root=str(root / "runs"),
                 seed=(int(job_id) % (2**31-1)), duration_s=job["seconds"])
        newcfg = private / f"config-{job_id}.json"
        private_json(newcfg, c)
        before = invoke_check(root, newcfg, baseline, private / f"before-{job_id}.json")
        boot_check(root, before)
        if v2.process_active():
            raise ValueError("other trainer or host active")
        v2.temperatures(p)
        run.mkdir(mode=0o700)
        private_json(private / "inflight.json", {"job": job_id, "kind": "experiment"})
        with log.open("xb") as out:
            proc = subprocess.Popen([sys.executable, "-B", "-m", "spire.train", "--config", str(newcfg),
                                     "--resume", "--resume-from", str(baseline), "--duration", str(job["seconds"])],
                                    cwd=root / "py", env=clean_env(), stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=subprocess.STDOUT)
        return {"proc": proc, "run": run, "stop": run / "STOP", "p": p, "id": job_id, "kind": "experiment",
                "deadline": time.monotonic()+job["seconds"]+180,
                "before": before["version"], "config": newcfg, "private": private,
                "seconds": job["seconds"]}
    if job["action"] == "evaluate":
        # Only evaluate a previously verified completed remote training job.
        run = directory(root / "runs" / f"dispatch-{job['job']}")
        verified = regular(private / f"verified-{job['job']}.json")
        receipt = json.loads(verified.read_text())
        ckpt = regular(directory(run / "ckpt") / "latest.pt")
        if receipt["sha"] != v2.sha(ckpt):
            raise ValueError("checkpoint changed after verification")
        last_event(run)
        stop = private / f"stop-{job_id}"
        if stop.exists() or stop.is_symlink():
            raise ValueError("stop file unexpectedly exists")
        private_json(private / "inflight.json", {"job": job_id, "kind": "evaluate"})
        with log.open("xb") as out:
            proc = invoke_check(root, config, ckpt, private / f"eval-{job_id}.json", mode="eval", panel=panel,
                                tag=f"dispatch-eval-{job_id}", stop_file=stop, log=out)
        return {"proc": proc, "stop": stop, "p": p, "id": job_id, "kind": "evaluate",
                "deadline": time.monotonic()+720, "private": private}
    raise ValueError("invalid operation")


def request_stop(active, reason="remote"):
    # Never remove STOP or signal a trainer. An exclusive regular file is enough.
    # Trainer startup may unlink STOP; recreate it until the process exits.
    p = active["stop"]
    if p.is_symlink():
        raise ValueError("invalid STOP")
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    os.close(fd)
    if not active.get("stop_requested"):
        active["stop_requested"] = True
        active["stop_reason"] = reason


def finish(active):
    if active["proc"].returncode != 0:
        return "managed process failed; checkpoint not promoted"
    if active.get("thermal_fault") or active.get("stop_reason") == "deadline":
        return "safety stop; outputs retained; local review required before another launch"
    if active["kind"] == "evaluate":
        r = json.loads(regular(active["private"] / f"eval-{active['id']}.json").read_text())
        if (not r["partial"] and r["completed"] == r["expected"] and r["expected"] > 0
                and not r["summary"].get("all", {}).get("failures", {})):
            (active["private"] / "pilot-eval").touch(mode=0o600, exist_ok=True)
        label = "evaluation partial" if r["partial"] else "evaluation complete"
        outcome = label + "; private local results retained"
        if active["p"].get("publish_aggregate"):
            n, total = r["completed"], r["expected"]
            a = r["summary"].get("all", {})
            wins, floor = a.get("wins"), a.get("mean_floor")
            if (type(n) is int and type(total) is int and 0 < n <= total
                    and type(wins) is int and 0 <= wins <= n
                    and type(floor) in (int,float) and math.isfinite(floor) and 0 <= floor <= 200):
                outcome += f"; {wins}/{n} wins ({100*wins/n:.2f}%); mean floor {floor:.2f}; {n}/{total} episodes"
        return outcome
    run, private = active["run"], active["private"]
    event = last_event(run)
    ckpt = regular(directory(run / "ckpt") / "latest.pt")
    summary = invoke_check(ROOT, active["config"], ckpt, private / f"after-{active['id']}.json")
    if summary["version"] <= active["before"]:
        return "no new updates verified; baseline preserved"
    private_json(private / f"verified-{active['id']}.json", {"sha": v2.sha(ckpt), "version": summary["version"]})
    if active["seconds"] <= PILOT_SECONDS:
        if event.get("reason") == "duration" and not active.get("stop_requested"):
            (private / "pilot-duration").touch(mode=0o600, exist_ok=True)
        if event.get("reason") == "stop_file" and active.get("stop_reason") == "remote":
            (private / "pilot-stop").touch(mode=0o600, exist_ok=True)
    outcome = "experiment stopped cleanly; new checkpoint and increased version verified; baseline preserved"
    if active["p"].get("publish_aggregate"):
        outcome += f"; version {summary['version']}; samples {summary['samples_seen']}"
    return outcome


def watchdog(active, shutdown):
    while active["proc"].poll() is None:
        try:
            v2.temperatures(active["p"])
            if active.get("stop_requested"):
                request_stop(active, active["stop_reason"])
            if shutdown.is_set() or time.monotonic() > active["deadline"]:
                request_stop(active, "shutdown" if shutdown.is_set() else "deadline")
        except Exception:
            active["thermal_fault"] = True
            try:
                request_stop(active, "thermal")
            except Exception as e:
                print("STOP request failed:", e, file=sys.stderr, flush=True)
        time.sleep(3)


def inspect(state, job_id=None):
    if job_id is None:
        run = directory(ROOT / "runs" / BASE_RUN)
        regular(directory(run / "ckpt") / "latest.pt")
        last_event(run)
        outcome = "baseline checkpoint present; clean stop record present; " + (
            "STOP retained" if (run / "STOP").exists() else "STOP absent")
    else:
        run = directory(ROOT / "runs" / f"dispatch-{job_id}")
        outcome = "managed run present"
    try:
        private, p = read_profile(state)
        if not p.get("publish_aggregate"):
            return outcome
        if job_id is None:
            r = json.loads(regular(private / "baseline-check.json").read_text())
        else:
            metrics = regular(run / "metrics.jsonl")
            with metrics.open("rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell()-262144))
                rows = f.read().splitlines()
            r = {}
            for line in reversed(rows):
                try:
                    row = json.loads(line)
                    if row.get("kind") == "train":
                        r = row
                        break
                except (ValueError, TypeError):
                    continue
        if type(r.get("version")) is int and type(r.get("samples_seen")) is int:
            outcome += f"; version {r['version']}; samples {r['samples_seen']}"
    except (OSError, ValueError, KeyError):
        pass
    return outcome


def report(pr, job_id, outcome):
    # A temporary GitHub outage must not abort a running GPU process.
    print(f"Job {job_id}: {outcome}", flush=True)
    try:
        v2.report(pr, job_id, outcome)
    except Exception as e:
        print("Remote report failed:", e, file=sys.stderr, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pr", type=int, default=2)
    ap.add_argument("--state", type=Path, default=STATE)
    ap.add_argument("--authorize-training", action="store_true")
    ap.add_argument("--allow-training", action="store_true")
    ap.add_argument("--publish-aggregate", action="store_true")
    a = ap.parse_args()
    os.umask(0o077)
    a.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if a.state.is_symlink() or a.state.stat().st_uid != os.getuid() or a.state.stat().st_mode & 0o077:
        raise ValueError("private state directory required")
    user = v2.gh("user")
    if user["id"] != v2.OWNER_ID or user["login"] != v2.OWNER:
        raise ValueError("unexpected GitHub identity")
    with (a.state / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.authorize_training:
            authorize(a.state, a.publish_aggregate)
            return
        shutdown = threading.Event()
        def stop_signal(_sig, _frame):
            shutdown.set()
        signal.signal(signal.SIGTERM, stop_signal)
        signal.signal(signal.SIGINT, stop_signal)
        active = None
        with sqlite3.connect(a.state / f"pr-{a.pr}.sqlite") as db:
            db.execute("CREATE TABLE IF NOT EXISTS seen(id INTEGER PRIMARY KEY)")
            db.execute("CREATE TABLE IF NOT EXISTS training_initialized(id INTEGER PRIMARY KEY)")
            if not db.execute("SELECT id FROM training_initialized").fetchone():
                initial = v2.comments(a.pr)
                with db:
                    db.executemany("INSERT OR IGNORE INTO seen(id) VALUES (?)", ((c["id"],) for c in initial))
                    db.execute("INSERT INTO training_initialized VALUES (1)")
            while not shutdown.is_set() or active:
                if active and active["proc"].poll() is not None:
                    active["thread"].join(timeout=5)
                    try:
                        result = finish(active)
                        if result.startswith(("experiment stopped cleanly", "evaluation complete", "evaluation partial")):
                            (active["private"] / "inflight.json").unlink()
                    except Exception as e:
                        print("Final verification failed:", e, file=sys.stderr, flush=True)
                        result = "managed process ended; final verification failed; local review required"
                    report(a.pr, active["id"], result)
                    active = None
                if shutdown.is_set():
                    if active:
                        request_stop(active, "shutdown")
                    time.sleep(1)
                    continue
                try:
                    comments = v2.comments(a.pr)
                except Exception as e:
                    print("Queue unavailable:", e, file=sys.stderr, flush=True)
                    time.sleep(5)
                    continue
                for c in comments:
                    job = parse_job(c, dt.datetime.now(dt.timezone.utc))
                    if not job or not v2.claim(db, c["id"]):
                        continue
                    jid, action = c["id"], job["action"]
                    try:
                        if action == "status":
                            result = "worker v3; " + ("managed job active" if active else
                                     "trainer/host active" if v2.process_active() else "no trainer/host detected")
                        elif action == "capabilities":
                            result = "worker v3; project=enabled; deploy=enabled; training=" + ("enabled" if a.allow_training else "disabled") + "; profile=" + ("present" if (a.state / "training-v3/profile.json").is_file() else "missing")
                        elif action == "inspect":
                            result = inspect(a.state, job.get("job"))
                        elif action == "stop":
                            if not active or active["id"] != job["job"]:
                                raise ValueError("no matching managed job")
                            request_stop(active)
                            result = "graceful STOP requested for exact managed job"
                        elif active or v2.process_active():
                            result = "operation refused while trainer/host active"
                        elif action == "stage":
                            v2.stage_commit(a.state, job["commit"])
                            result = "exact commit staged in separate private worktree"
                        elif action == "test":
                            result = v2.test_commit(a.state, job, jid)
                        elif action == "deploy":
                            result = v2.deploy_commit(a.state, job["commit"])
                        elif not a.allow_training:
                            result = "GPU operations disabled by local policy"
                        elif action == "authorize":
                            authorize(a.state, a.publish_aggregate)
                            result = "locally authorized profile enrolled; full checkpoint, real host boot hashes and ROCm verified; baseline copied"
                        elif action == "preflight":
                            root, private, _, config, baseline, _ = checks(a.state)
                            summary = invoke_check(root, config, baseline, private / f"preflight-{jid}.json")
                            boot_check(root, summary)
                            result = "approved checkpoint, real host boot hashes, ROCm and resource checks passed"
                        else:
                            active = prepare(a.state, job, jid)
                            thread = threading.Thread(target=watchdog, args=(active, shutdown), daemon=True)
                            active["thread"] = thread
                            thread.start()
                            result = "managed " + action + " started; thermal watchdog active"
                    except Exception as e:
                        print(f"Job {jid}: {e}", file=sys.stderr, flush=True)
                        result = "failed closed; private local log retained"
                    report(a.pr, jid, result)
                time.sleep(5 if active else 15)


if __name__ == "__main__":
    main()
