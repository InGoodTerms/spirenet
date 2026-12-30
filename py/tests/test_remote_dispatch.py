"""Offline unit tests for dispatch trust boundaries; no GitHub, GPU or trainer access."""
import datetime as dt
import importlib.util
from pathlib import Path
import sqlite3
import tempfile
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

    def test_empty_sensors_fail_closed(self):
        with self.assertRaises(ValueError):
            dispatch.temperatures({})


if __name__ == "__main__":
    unittest.main()
