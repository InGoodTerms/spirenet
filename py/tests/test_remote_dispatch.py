"""Offline unit tests for dispatch trust boundaries; no GitHub, GPU or trainer access."""
import datetime as dt
import importlib.util
from pathlib import Path
import sqlite3
import tempfile
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("remote_dispatch", Path(__file__).resolve().parents[1] / "scripts" / "remote_dispatch.py")
if spec is None or spec.loader is None:
    raise RuntimeError("dispatcher import failed")
dispatch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dispatch)

NOW = dt.datetime(2026, 12, 30, 18, tzinfo=dt.timezone.utc)
STAMP = NOW.isoformat()


def comment(body='SPIRE_JOB_V1\n{"action":"status"}'):
    return dict(id=7, body=body, created_at=STAMP, updated_at=STAMP, author_association="OWNER",
                user=dict(id=dispatch.OWNER_ID, login=dispatch.OWNER, type="User"))


class DispatchTests(unittest.TestCase):
    def test_valid_owner_status_and_resume(self):
        self.assertEqual(dispatch.parse_job(comment(), NOW), {"action": "status"})
        self.assertEqual(dispatch.parse_job(comment('SPIRE_JOB_V1\n{"action":"resume","seconds":3600}'), NOW),
                         {"action": "resume", "seconds": 3600})

    def test_fake_owner_and_wrong_association(self):
        for field, value in (("id", 1), ("login", "someone"), ("type", "Bot")):
            c = comment()
            c["user"][field] = value
            self.assertIsNone(dispatch.parse_job(c, NOW))
        c = comment()
        c["author_association"] = "MEMBER"
        self.assertIsNone(dispatch.parse_job(c, NOW))

    def test_stale_future_and_edited(self):
        for now in (NOW - dt.timedelta(seconds=1), NOW + dt.timedelta(seconds=601)):
            self.assertIsNone(dispatch.parse_job(comment(), now))
        c = comment()
        c["updated_at"] = (NOW + dt.timedelta(seconds=1)).isoformat()
        self.assertIsNone(dispatch.parse_job(c, NOW))

    def test_reject_extra_fields_and_arbitrary_commands(self):
        for body in ('{"action":"status","shell":"whoami"}', '{"action":"exec","cmd":"ls"}',
                     '{"action":"resume","seconds":true}', '{"action":"resume","seconds":59}',
                     '{"action":"resume","seconds":28801}', '{"action":"resume","seconds":600.0}',
                     '{"action":"resume","seconds":600,"config":"evil.json"}',
                     '{"action":"status","action":"status"}', '[]', '{bad}', '{"action":"stop"}'):
            self.assertIsNone(dispatch.parse_job(comment("SPIRE_JOB_V1\n" + body), NOW), body)

    def test_durable_at_most_once(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "seen.sqlite"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE seen(id INTEGER PRIMARY KEY)")
                self.assertTrue(dispatch.claim(db, 7))
                self.assertFalse(dispatch.claim(db, 7))
            with sqlite3.connect(path) as db:
                self.assertFalse(dispatch.claim(db, 7))
                self.assertTrue(dispatch.claim(db, 8))

    def test_backup_is_exact_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "latest.pt"
            src.write_bytes(b"test weights")
            backup = dispatch.backup_checkpoint(src, 7)
            self.assertEqual(backup.read_bytes(), src.read_bytes())
            with self.assertRaises(FileExistsError):
                dispatch.backup_checkpoint(src, 7)
            self.assertEqual(src.read_bytes(), b"test weights")

    def test_public_report_has_no_path_or_command(self):
        with patch.object(dispatch, "gh") as gh:
            dispatch.report(2, 7, "worker online")
            gh.assert_called_once_with("repos/InGoodTerms/spirenet/issues/2/comments", "-X", "POST",
                                       "-f", "body=SPIRE_RESULT_V1 job 7: worker online")

    def test_project_schema(self):
        commit = "a" * 40
        for action in ("stage", "deploy"):
            job = {"action": action, "commit": commit}
            self.assertEqual(dispatch.parse_job(comment(dispatch.PREFIX + __import__("json").dumps(job)), NOW), job)
        valid = {"action": "test", "commit": commit, "suite": "dashboard"}
        self.assertEqual(dispatch.parse_job(comment(dispatch.PREFIX + __import__("json").dumps(valid)), NOW), valid)
        for override in ({"commit": "HEAD"}, {"commit": "-" + "a"*39}, {"suite": "../../secret"},
                         {"args": ["bash"]}, {"commit": ["a"]}):
            self.assertIsNone(dispatch.parse_job(comment(dispatch.PREFIX + __import__("json").dumps(valid | override)), NOW))
        self.assertEqual(dispatch.parse_job(comment(dispatch.PREFIX + '{"action":"capabilities"}'), NOW),
                         {"action": "capabilities"})

    def test_deploy_paths_regular_scoped_only(self):
        header = ":100644 100644 1234567 7654321 M"
        self.assertEqual(dispatch.deployment_paths(header + "\0py/spire/dashboard_pro.py\0"),
                         ["py/spire/dashboard_pro.py"])
        for name in ("py/spire/train.py", "host/game/sts2.dll", "docs/project/../secrets.md",
                     "py/tests/test_dashboard_pro.py/evil.py", ".github/workflows/test.yml"):
            with self.assertRaises(ValueError, msg=name):
                dispatch.deployment_paths(header + "\0" + name + "\0")
        for bad in (header.replace("100644 100644", "100644 120000"),
                    header.replace("100644 100644", "100644 000000"),
                    header.replace(" M", " D")):
            with self.assertRaises(ValueError):
                dispatch.deployment_paths(bad + "\0docs/project/test.md\0")

    def test_real_git_diff_and_fast_forward_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q", td], check=True)
            def run(*args):
                return dispatch.project_git(root, *args)
            run("config", "user.email", "test@example.invalid")
            run("config", "user.name", "Test")
            p = root / "docs/project/test.md"
            p.parent.mkdir(parents=True)
            p.write_text("original\n")
            run("add", ".")
            run("commit", "-qm", "base")
            old = run("rev-parse", "HEAD").strip()
            p.write_text("changed\n")
            run("add", ".")
            run("commit", "-qm", "change")
            new = run("rev-parse", "HEAD").strip()
            raw = run("diff", "--raw", "--no-renames", "-z", old, new)
            self.assertEqual(dispatch.deployment_paths(raw), ["docs/project/test.md"])
            with self.assertRaises(subprocess.CalledProcessError):
                run("merge-base", "--is-ancestor", new, old)

    def test_real_git_docs_only_deploy_and_dirty_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            repo = home / "Projects/spirenet"
            repo.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", "-b", dispatch.DEPLOY_BRANCH, str(repo)], check=True)
            def run(*args):
                return dispatch.project_git(repo, *args)
            run("config", "user.email", "test@example.invalid")
            run("config", "user.name", "Test")
            run("remote", "add", "origin", dispatch.PROJECT_URL)
            p = repo / "docs/project/test.md"
            p.parent.mkdir(parents=True)
            p.write_text("original\n")
            run("add", ".")
            run("commit", "-qm", "base")
            old = run("rev-parse", "HEAD").strip()
            p.write_text("changed\n")
            run("add", ".")
            run("commit", "-qm", "change")
            new = run("rev-parse", "HEAD").strip()
            bare = home / "stage.git"
            subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(bare)], check=True)
            run("reset", "--hard", old)
            state = home / "state"
            state.mkdir()
            with patch.object(dispatch.Path, "home", return_value=home), \
                 patch.object(dispatch, "process_active", return_value=False), \
                 patch.object(dispatch, "stage_commit", return_value=(bare, repo)):
                p.write_text("dirty\n")
                with self.assertRaises(ValueError):
                    dispatch.deploy_commit(state, new)
                self.assertEqual(p.read_text(), "dirty\n")
                p.write_text("original\n")
                self.assertIn("deployed", dispatch.deploy_commit(state, new))
                self.assertEqual(run("rev-parse", "HEAD").strip(), new)
                self.assertEqual(p.read_text(), "changed\n")

    def test_active_training_blocks_test_and_deploy(self):
        with patch.object(dispatch, "process_active", return_value=True), patch.object(dispatch, "stage_commit") as stage:
            with self.assertRaises(ValueError):
                dispatch.test_commit(Path("/not-used"), {"commit": "a"*40, "suite": "dispatch"}, 1)
            with self.assertRaises(ValueError):
                dispatch.deploy_commit(Path("/not-used"), "a"*40)
            stage.assert_not_called()

    def test_unavailable_sandbox_does_not_execute(self):
        with patch.object(dispatch.shutil, "which", return_value=None):
            with self.assertRaises(ValueError):
                dispatch.test_command(Path("/not-used"), "dispatch")

    def test_no_receipt_on_failed_sandbox(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            commit = "a"*40
            with patch.object(dispatch, "process_active", return_value=False), \
                 patch.object(dispatch, "stage_commit", return_value=(root, root)), \
                 patch.object(dispatch, "test_command", return_value=["bwrap"]), \
                 patch.object(dispatch.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
                result = dispatch.test_commit(root, {"commit": commit, "suite": "dashboard"}, 1)
            self.assertIn("failed", result)
            self.assertFalse((root / f"passed-{commit}-dashboard").exists())

    def test_empty_sensors_fail_closed(self):
        with self.assertRaises(ValueError):
            dispatch.temperatures({})


if __name__ == "__main__":
    unittest.main()

