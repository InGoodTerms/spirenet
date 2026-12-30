#!/usr/bin/env python3
"""Project-scoped, owner-authenticated dispatch. No arbitrary remote shell."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import resource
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
PROJECT_URL = "https://github.com/InGoodTerms/spirenet.git"
DEPLOY_BRANCH = "port/v0.115.0"
COMMIT_RE = re.compile(r"[0-9a-f]{40}")
TEST_SUITES = ("dispatch", "dashboard")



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
    if job in ({"action": "status"}, {"action": "capabilities"}):
        return job
    if (set(job) == {"action", "seconds"} and job["action"] == "resume"
            and type(job["seconds"]) is int and 60 <= job["seconds"] <= MAX_DURATION):
        return job
    if (set(job) == {"action", "commit"} and job["action"] in ("stage", "deploy")
            and isinstance(job["commit"], str) and COMMIT_RE.fullmatch(job["commit"])):
        return job
    if (set(job) == {"action", "commit", "suite"} and job["action"] == "test"
            and isinstance(job["commit"], str) and COMMIT_RE.fullmatch(job["commit"])
            and job["suite"] in TEST_SUITES):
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


def project_git(root, *args, local_fetch=False, timeout=90):
    """Use fixed git arguments, no inherited git overrides or external protocols."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(
        ["git", "-C", str(root), "-c", "core.hooksPath=/dev/null",
         "-c", "protocol.file.allow=" + ("always" if local_fetch else "never"),
         "-c", "protocol.ext.allow=never", "-c", "submodule.recurse=false",
         "-c", "core.fsmonitor=false", *args],
        env=env, text=True, timeout=timeout)


def validate_sha(commit):
    if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit):
        raise ValueError("invalid commit")


def stage_commit(state, commit):
    """Fetch only the exact commit from the fixed public fork, into a private repo."""
    validate_sha(commit)
    if shutil.disk_usage(state).free < 5 * 1024**3:
        raise ValueError("insufficient disk for staged source")
    base = state / "project"
    base.mkdir(mode=0o700, exist_ok=True)
    if base.is_symlink():
        raise ValueError("invalid stage directory")
    bare = base / "objects.git"
    if not bare.exists():
        project_git(base, "init", "--bare", str(bare))
    if bare.is_symlink() or project_git(bare, "rev-parse", "--is-bare-repository").strip() != "true":
        raise ValueError("invalid staging repository")
    worktrees = base / "worktrees"
    worktrees.mkdir(mode=0o700, exist_ok=True)
    if worktrees.is_symlink():
        raise ValueError("invalid worktree directory")
    tree = worktrees / commit
    if tree.is_symlink():
        raise ValueError("invalid worktree")
    if not tree.exists():
        project_git(bare, "fetch", "--no-tags", "--no-recurse-submodules",
                    PROJECT_URL, commit, timeout=180)
        if project_git(bare, "rev-parse", "FETCH_HEAD").strip() != commit:
            raise ValueError("fetch did not resolve to requested commit")
        project_git(bare, "worktree", "add", "--detach", str(tree), commit)
    if (project_git(tree, "rev-parse", "HEAD").strip() != commit
            or project_git(tree, "status", "--porcelain", "--untracked-files=all")):
        raise ValueError("staged tree changed")
    return bare, tree


def test_command(tree, suite):
    """CPU-only read-only checkout; namespace failure never falls back to host execution."""
    if suite not in TEST_SUITES:
        raise ValueError("unknown test suite")
    bwrap = shutil.which("bwrap")
    python = Path(sys.executable).resolve()
    if not bwrap or not python.is_relative_to("/usr"):
        raise ValueError("bubblewrap and a system Python are required")
    cmd = [bwrap, "--unshare-all", "--die-with-parent", "--new-session",
           "--clearenv", "--ro-bind", "/usr", "/usr", "--dev", "/dev",
           "--proc", "/proc", "--tmpfs", "/tmp", "--dir", "/home",
           "--dir", "/etc", "--ro-bind", str(tree), "/project",
           "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin",
           "--setenv", "LANG", "C.UTF-8", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
           "--setenv", "CUDA_VISIBLE_DEVICES", "", "--setenv", "HIP_VISIBLE_DEVICES", "",
           "--setenv", "OMP_NUM_THREADS", "1", "--chdir", "/project/py"]
    for path in ("/bin", "/sbin", "/lib", "/lib64"):
        if os.path.islink(path):
            cmd += ["--symlink", os.readlink(path), path]
        elif os.path.isdir(path):
            cmd += ["--ro-bind", path, path]
    if Path("/etc/ld.so.cache").is_file():
        cmd += ["--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache"]
    if suite == "dispatch":
        targets = ["tests/test_remote_dispatch.py"]
    else:
        targets = sorted(f"tests/{p.name}" for p in (tree / "py/tests").glob("test_dashboard_pro*.py")
                         if p.is_file() and not p.is_symlink())
        if not targets:
            raise ValueError("no dashboard tests in requested commit")
    return cmd + [str(python), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets]


def test_limits():
    # Bound local resource usage even if a test emits excessive output.
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024**2, 16 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))


def test_commit(state, job, job_id):
    if process_active():
        raise ValueError("trainer or host active: CPU tests postponed")
    _, tree = stage_commit(state, job["commit"])
    cmd = test_command(tree, job["suite"])
    if process_active():
        raise ValueError("trainer or host active")
    with (state / f"test-{job_id}.log").open("xb") as log:
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, timeout=180, preexec_fn=test_limits)
    if result.returncode != 0:
        return "isolated tests failed or sandbox unavailable; local log retained"
    receipt = state / f"passed-{job['commit']}-{job['suite']}"
    receipt.touch(mode=0o600, exist_ok=True)
    return "isolated CPU tests passed"


def deployment_paths(raw):
    """Only regular added/modified dashboard/docs files; no deletes, modes, symlinks."""
    entries = raw.split("\0")
    if entries[-1] != "":
        raise ValueError("invalid git diff")
    paths = []
    for i in range(0, len(entries) - 1, 2):
        header, path = entries[i:i+2]
        match = re.fullmatch(r":(000000|100644) (100644) [0-9a-f]+ [0-9a-f]+ ([AM])", header)
        if not match:
            raise ValueError("deployment contains unsupported change")
        if not (re.fullmatch(r"docs/project/[A-Za-z0-9_./-]+\.md", path)
                or path == "py/spire/dashboard_pro.py"
                or re.fullmatch(r"py/tests/test_dashboard_pro[A-Za-z0-9_]*\.py", path)):
            raise ValueError("deployment outside routine scope")
        if any(part in ("", ".", "..") for part in path.split("/")):
            raise ValueError("invalid path")
        paths.append(path)
    return paths


def deploy_commit(state, commit):
    """Explicit commit, fast-forward only, verified CPU test for dashboard changes."""
    if process_active():
        raise ValueError("trainer or host active: deployment blocked")
    bare, _ = stage_commit(state, commit)
    root = (Path.home() / "Projects/spirenet").resolve(strict=True)
    if (project_git(root, "rev-parse", "--show-toplevel").strip() != str(root)
            or project_git(root, "branch", "--show-current").strip() != DEPLOY_BRANCH
            or project_git(root, "remote", "get-url", "origin").strip() != PROJECT_URL):
        raise ValueError("unexpected local checkout")
    if project_git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("tracked changes in local checkout")
    old = project_git(root, "rev-parse", "HEAD").strip()
    if old == commit:
        return "requested commit already deployed"
    project_git(root, "fetch", "--no-tags", "--no-recurse-submodules", str(bare), commit,
                local_fetch=True)
    project_git(root, "merge-base", "--is-ancestor", old, commit)
    changed = deployment_paths(project_git(root, "diff", "--raw", "--no-renames", "-z", old, commit))
    if not changed:
        raise ValueError("empty deployment")
    if any(p.startswith("py/") for p in changed):
        if not (state / f"passed-{commit}-dashboard").is_file():
            raise ValueError("dashboard CPU test receipt missing")
    project_git(root, "diff", "--check", old, commit)
    # git also refuses overwrite of untracked files, including ignored files.
    if (process_active() or project_git(root, "rev-parse", "HEAD").strip() != old
            or project_git(root, "status", "--porcelain", "--untracked-files=no")):
        raise ValueError("checkout or process state changed")
    project_git(root, "merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", commit)
    if project_git(root, "rev-parse", "HEAD").strip() != commit:
        raise ValueError("deployment verification failed")
    return "routine project commit deployed; verified local HEAD"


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
    ap.add_argument("--allow-project", action="store_true")
    ap.add_argument("--allow-deploy", action="store_true")
    ap.add_argument("--profile", type=Path)
    a = ap.parse_args()
    if a.pr <= 0 or (a.allow_resume and a.profile is None):
        ap.error("positive PR and local profile required for resume")
    if a.allow_deploy and not a.allow_project:
        ap.error("deployment requires project operations enabled")
    os.umask(0o077)
    a.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if a.state.is_symlink() or a.state.stat().st_uid != os.getuid() or a.state.stat().st_mode & 0o077:
        raise SystemExit("state directory must be private and owner-writable")
    if a.allow_resume:
        if a.profile.is_symlink() or a.profile.stat().st_uid != os.getuid() or a.profile.stat().st_mode & 0o077:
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
            if a.allow_project:
                db.execute("CREATE TABLE IF NOT EXISTS project_initialized(id INTEGER PRIMARY KEY)")
                if not db.execute("SELECT id FROM project_initialized").fetchone():
                    initial = comments(a.pr)
                    with db:
                        db.executemany("INSERT OR IGNORE INTO seen(id) VALUES (?)",
                                       ((c["id"],) for c in initial))
                        db.execute("INSERT INTO project_initialized VALUES (1)")
                    print("Project operations enrolled; only fresh jobs accepted.", flush=True)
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
                        elif job["action"] == "capabilities":
                            outcome = (f"worker v2; project={'enabled' if a.allow_project else 'disabled'}; "
                                       f"deploy={'enabled' if a.allow_deploy else 'disabled'}; "
                                       f"resume={'enabled' if a.allow_resume else 'disabled'}; "
                                       f"sandbox_binary={'present' if shutil.which('bwrap') else 'missing'}")
                        elif job["action"] in ("stage", "test", "deploy"):
                            if not a.allow_project:
                                outcome = "project operations disabled by local policy"
                            elif job["action"] == "stage":
                                if process_active():
                                    raise ValueError("trainer or host active")
                                stage_commit(a.state, job["commit"])
                                outcome = "exact commit staged in separate private worktree"
                            elif job["action"] == "test":
                                outcome = test_commit(a.state, job, job_id)
                            elif not a.allow_deploy:
                                outcome = "deployment disabled by local policy"
                            else:
                                outcome = deploy_commit(a.state, job["commit"])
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

