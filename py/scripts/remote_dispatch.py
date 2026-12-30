#!/usr/bin/env python3
"""Pilot: owner-authenticated PR-comment queue; no arbitrary commands or code updates."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time

REPO = "InGoodTerms/spirenet"
OWNER = "InGoodTerms"
OWNER_ID = 325420812
PREFIX = "SPIRE_JOB_V1\n"
MAX_AGE = 600
MAX_DURATION = 28800


def gh(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args], text=True, timeout=60))


def parse_job(comment, now):
    """Use server metadata, not a claimed identity in a comment. Reject edits and stale jobs."""
    user = comment.get("user") or {}
    if (user.get("id") != OWNER_ID or user.get("login") != OWNER
            or comment.get("author_association") != "OWNER"
            or user.get("type") != "User"
            or comment.get("created_at") != comment.get("updated_at")):
        return None
    body = comment.get("body") or ""
    if not body.startswith(PREFIX) or len(body) > 250:
        return None
    try:
        age = (now - dt.datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))).total_seconds()
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise ValueError("duplicate")
                result[key] = value
            return result
        job = json.loads(body[len(PREFIX):], object_pairs_hook=pairs)
    except (KeyError, ValueError, TypeError, AttributeError):
        return None
    if not 0 <= age <= MAX_AGE or not isinstance(job, dict):
        return None
    if job == {"action": "status"}:
        return job
    if (set(job) == {"action", "seconds"} and job["action"] == "resume"
            and type(job["seconds"]) is int and 60 <= job["seconds"] <= MAX_DURATION):
        return job
    return None


def process_active():
    for proc in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = proc.read_bytes().split(b"\0")
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            continue
        if b"spire.train" in args or any(Path(os.fsdecode(a)).name in ("SpireHost", "SpireHost.dll")
                                         for a in args[:4] if a):
            return True
    return False


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, timeout=15).strip()


def temperatures(profile):
    sensors = profile.get("sensors")
    if not isinstance(sensors, list) or not sensors:
        raise ValueError("thermal sensors required")
    for sensor in sensors:
        path = Path(sensor["path"])
        if (not re.fullmatch(r"/sys/class/hwmon/hwmon[0-9]+/temp[0-9]+_input", str(path))
                or type(sensor["max_c"]) not in (int, float)
                or not 20 <= sensor["max_c"] <= 110):
            raise ValueError("invalid thermal sensor")
        # Verify device and sensor labels after reboot or hwmon renumbering.
        if (path.parent.joinpath("name").read_text().strip() != sensor["driver"]
                or path.with_name(path.name.replace("_input", "_label")).read_text().strip() != sensor["label"]
                or str(path.parent.resolve()) != sensor["device_path"]):
            raise ValueError("sensor identity changed")
        value = int(path.read_text().strip()) / 1000
        if not 0 < value < sensor["max_c"]:
            raise ValueError("temperature too high or invalid")


def checked_profile(profile_path, job):
    # All filesystem paths and config contents originate from a locally approved profile.
    p = json.loads(profile_path.read_text())
    root = Path(p["root"]).resolve(strict=True)
    config = (root / p["config"]).resolve(strict=True)
    if not config.is_relative_to(root / "py" / "configs" / "runs"):
        raise ValueError("configuration outside approved directory")
    if git(root, "branch", "--show-current") != p["branch"] or git(root, "rev-parse", "HEAD") != p["commit"]:
        raise ValueError("branch or commit differs from reviewed profile")
    subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"], check=True, timeout=15)
    if sha(config) != p["config_sha256"]:
        raise ValueError("configuration hash changed")
    c = json.loads(config.read_text())
    if (not re.fullmatch(r"[A-Za-z0-9_.-]+", c["run_name"]) or c["run_name"] in (".", "..")
            or c.get("resume_from") or c.get("max_updates") is not None
            or any(v for k, v in c.items() if k.startswith("migrate_") or k in ("rules_free", "reset_seat_symmetry_optimizer"))):
        raise ValueError("configuration not suitable for bounded resume")
    run_root = Path(c.get("run_root", root / "runs"))
    if not run_root.is_absolute():
        run_root = root / "py" / run_root
    run = (run_root / c["run_name"]).resolve(strict=True)
    if run.parent != (root / "runs").resolve(strict=True) or run.name != p["run_name"]:
        raise ValueError("unexpected run directory")
    ckpt = run / "ckpt" / "latest.pt"
    if (not ckpt.is_file() or ckpt.is_symlink() or ckpt.stat().st_size == 0
            or ckpt.parent.resolve() != run / "ckpt"
            or (run / "STOP").exists() or (run / "STOP").is_symlink()):
        raise ValueError("missing checkpoint or STOP exists")
    # Require a confirmed normal stop before a remote resume. Old/malformed events fail closed.
    with (run / "metrics.jsonl").open("rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 131072))
        last = json.loads(f.read().splitlines()[-1])
    if not (last.get("kind") == "event" and last.get("what") == "stop" and last.get("code") == 0):
        raise ValueError("previous training did not verify a clean stop")
    if not (60 <= job["seconds"] <= min(MAX_DURATION, p["max_seconds"])):
        raise ValueError("duration outside locally approved bounds")
    if shutil.disk_usage(run).free < max(2 * ckpt.stat().st_size, 5 * 1024**3):
        raise ValueError("insufficient free disk")
    mem = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.M)
    if (type(p["min_ram_gib"]) not in (int, float) or not 1 <= p["min_ram_gib"] <= 128
            or not mem or int(mem.group(1)) * 1024 < p["min_ram_gib"] * 1024**3):
        raise ValueError("insufficient available RAM")
    if process_active():
        raise ValueError("existing trainer or host")
    temperatures(p)
    return p, root, config, run, ckpt


def backup_checkpoint(ckpt, job_id):
    backup = ckpt.with_name("dispatch-" + str(job_id) + ".pt")
    original = sha(ckpt)
    with ckpt.open("rb") as src, backup.open("xb") as dst:
        shutil.copyfileobj(src, dst)
        dst.flush()
        os.fsync(dst.fileno())
    if original != sha(backup) or original != sha(ckpt):
        raise ValueError("checkpoint changed during backup")
    return backup


def run_resume(profile, job, job_id, state_dir):
    p, root, config, run, ckpt = checked_profile(profile, job)
    env = {**os.environ, "HIP_VISIBLE_DEVICES": "0"}
    # Validate the exact GPU and installed ROCm before touching the run.
    min_vram = p["min_vram_gib"]
    if type(min_vram) not in (int, float) or not 1 <= min_vram <= 16:
        raise ValueError("invalid VRAM threshold")
    subprocess.run([sys.executable, "-c",
                    "import sys, torch; assert torch.version.hip and torch.cuda.is_available(); "
                    "assert '9070' in torch.cuda.get_device_name(0); "
                    "assert torch.cuda.mem_get_info(0)[0] >= float(sys.argv[1]) * 1024**3", str(min_vram)],
                   env=env, cwd=root / "py", check=True, timeout=90)
    # Recheck after GPU initialization, then use an explicit immutable resume source.
    p, root, config, run, ckpt = checked_profile(profile, job)
    backup = backup_checkpoint(ckpt, job_id)
    p, root, config, run, ckpt = checked_profile(profile, job)
    with (state_dir / f"job-{job_id}.log").open("xb") as log:
        proc = subprocess.Popen([sys.executable, "-B", "-m", "spire.train",
                                 "--config", str(config), "--resume", "--resume-from",
                                 str(backup), "--duration", str(job["seconds"])],
                                cwd=root / "py", env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + job["seconds"] + 120
        stop_requested = False
        while proc.poll() is None:
            try:
                temperatures(p)
                if time.monotonic() > deadline:
                    raise ValueError("duration grace exceeded")
            except (OSError, ValueError, KeyError):
                if not stop_requested:
                    # Never force-kill or remove STOP: the trainer owns graceful shutdown.
                    (run / "STOP").touch(exist_ok=True)
                    stop_requested = True
            time.sleep(5)
        if stop_requested:
            return "STOP requested locally; review checkpoint before any resume"
        return "trainer exited successfully; verify local stop record" if proc.returncode == 0 else "trainer failed; review local log"


def comments(pr):
    pages = gh(f"repos/{REPO}/issues/{pr}/comments?per_page=100", "--paginate", "--slurp")
    return sorted((c for page in pages for c in page), key=lambda c: c["id"])


def report(pr, job_id, outcome):
    # Public PR: never upload local paths, host data, raw metrics, logs, or secrets.
    gh(f"repos/{REPO}/issues/{pr}/comments", "-X", "POST",
       "-f", f"body=SPIRE_RESULT_V1 job {job_id}: {outcome}")


def claim(db, job_id):
    with db:
        cur = db.execute("INSERT OR IGNORE INTO seen(id) VALUES (?)", (job_id,))
    return cur.rowcount == 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pr", required=True, type=int)
    ap.add_argument("--state", type=Path, default=Path.home() / ".local/state/spire-dispatch")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--allow-resume", action="store_true")
    ap.add_argument("--profile", type=Path)
    a = ap.parse_args()
    if a.pr <= 0 or (a.allow_resume and a.profile is None):
        ap.error("positive PR and local profile required for resume")
    os.umask(0o077)
    a.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if a.state.stat().st_uid != os.getuid() or a.state.stat().st_mode & 0o077:
        raise SystemExit("state directory must be private and owner-writable")
    if a.allow_resume:
        if a.profile.stat().st_uid != os.getuid() or a.profile.stat().st_mode & 0o077:
            raise SystemExit("profile must be private and owned by local user")
    user = gh("user")
    if user["id"] != OWNER_ID or user["login"] != OWNER:
        raise SystemExit("gh must authenticate as the expected owner")
    with (a.state / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with sqlite3.connect(a.state / f"pr-{a.pr}.sqlite") as db:
            db.execute("CREATE TABLE IF NOT EXISTS seen(id INTEGER PRIMARY KEY)")
            db.execute("CREATE TABLE IF NOT EXISTS initialized(id INTEGER PRIMARY KEY)")
            if not db.execute("SELECT id FROM initialized").fetchone():
                # Enroll only; never execute jobs posted before first local enrollment.
                initial = comments(a.pr)
                with db:
                    db.executemany("INSERT OR IGNORE INTO seen(id) VALUES (?)", ((c["id"],) for c in initial))
                    db.execute("INSERT INTO initialized VALUES (1)")
                print("Enrolled; post a fresh status job now.", flush=True)
                if a.once:
                    return
            while True:
                for c in comments(a.pr):
                    job = parse_job(c, dt.datetime.now(dt.timezone.utc))
                    if not job or not claim(db, c["id"]):
                        continue
                    job_id = c["id"]
                    outcome = "failed closed; review local console"
                    try:
                        if job["action"] == "status":
                            outcome = "worker online; trainer/host active" if process_active() else "worker online; no trainer/host detected"
                        elif not a.allow_resume:
                            outcome = "resume disabled by local policy"
                        else:
                            outcome = run_resume(a.profile, job, job_id, a.state)
                    except Exception as e:
                        print(f"Job {job_id}: {e}", file=sys.stderr, flush=True)
                    print(f"Job {job_id}: {outcome}", flush=True)
                    report(a.pr, job_id, outcome)
                if a.once:
                    return
                time.sleep(30)


if __name__ == "__main__":
    main()
