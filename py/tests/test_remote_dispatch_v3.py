"""Offline V3 safety tests; no GPU/host or live GitHub calls."""
import datetime as dt
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import remote_dispatch_v3 as d

NOW = dt.datetime(2026, 12, 30, 22, tzinfo=dt.timezone.utc)

def comment(job):
    return {"id": 7, "body": d.v2.PREFIX + json.dumps(job),
            "created_at": NOW.isoformat(), "updated_at": NOW.isoformat(),
            "author_association": "OWNER",
            "user": {"id": d.v2.OWNER_ID, "login": d.v2.OWNER, "type": "User"}}

class Tests(unittest.TestCase):
    def test_strict_training_jobs(self):
        for job in ({"action": "experiment", "seconds": 600},
                    {"action": "experiment", "seconds": 3600, "source": 7},
                    {"action": "stop", "job": 712},
                    {"action": "evaluate", "job": 7}, {"action": "inspect"}, {"action": "preflight"}):
            self.assertEqual(d.parse_job(comment(job), NOW), job)
        for job in ({"action": "resume", "seconds": 600},
                    {"action": "experiment", "seconds": 28801},
                    {"action": "experiment", "seconds": 600, "source": "../latest.pt"},
                    {"action": "experiment", "seconds": True},
                    {"action": "experiment", "seconds": 600, "command": "bash"},
                    {"action": "stop", "job": -1}, {"action": "evaluate", "job": True}):
            self.assertIsNone(d.parse_job(comment(job), NOW))

    def test_owner_and_expiry(self):
        c = comment({"action": "experiment", "seconds": 600})
        c["user"]["id"] = 12
        self.assertIsNone(d.parse_job(c, NOW))
        self.assertIsNone(d.parse_job(comment({"action":"stop","job":3}), NOW+dt.timedelta(seconds=601)))

    def test_stop_is_exact_and_no_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "STOP"
            active = {"stop": path}
            d.request_stop(active)
            self.assertTrue(path.is_file())
            self.assertEqual(active["stop_reason"], "remote")
            d.request_stop(active, "thermal")
            self.assertEqual(active["stop_reason"], "remote")
            other = Path(td) / "other"
            other.write_text("untouched")
            path.unlink()
            path.symlink_to(other)
            with self.assertRaises(ValueError):
                d.request_stop({"stop": path})
            self.assertEqual(other.read_text(), "untouched")

    def test_stop_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            run = Path(td)
            p = run / "metrics.jsonl"
            p.write_text('{"kind":"event","what":"stop","reason":"stop_file","code":0}\n')
            self.assertEqual(d.last_event(run)["reason"], "stop_file")
            p.write_text('{"kind":"event","what":"stop","code":1}\n')
            with self.assertRaises(ValueError):
                d.last_event(run)

    def test_long_run_requires_two_pilots(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.object(d, "checks", return_value=(root, root, {"max_seconds": 28800}, None, None, None)):
                with self.assertRaisesRegex(ValueError, "both short"):
                    d.prepare(root, {"action":"experiment","seconds":3600}, 1)

    def test_missing_source_not_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.object(d, "checks", return_value=(root, root, {"max_seconds": 28800}, None, None, None)):
                with self.assertRaises(ValueError):
                    d.prepare(root, {"action":"experiment","seconds":600,"source":80}, 1)

    def test_config_migrations_blocked(self):
        with self.assertRaises(ValueError):
            d.config_allowed({"run_name":d.BASE_RUN,"migrate_calc":True})
        with self.assertRaises(ValueError):
            d.config_allowed({"run_name":"wrong"})

    def test_no_secrets_in_child_environment(self):
        with patch.dict(d.os.environ, {"GH_TOKEN": "not-a-real-token", "PYTHONPATH": "/somewhere"}):
            e = d.clean_env()
            self.assertNotIn("GH_TOKEN", e)
            self.assertNotIn("PYTHONPATH", e)
            self.assertEqual(e["HIP_VISIBLE_DEVICES"], "0")

if __name__ == "__main__":
    unittest.main()
