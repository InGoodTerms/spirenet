"""Offline-only V4 bounded mixed pilot policy tests."""
from copy import deepcopy
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import remote_dispatch_v4 as d

NOW = dt.datetime(2026, 12, 31, 15, tzinfo=dt.timezone.utc)


def comment(job):
    return {"id": 7, "body": d.v2.PREFIX + json.dumps(job),
            "created_at": NOW.isoformat(), "updated_at": NOW.isoformat(),
            "author_association": "OWNER",
            "user": {"id": d.v2.OWNER_ID, "login": d.v2.OWNER, "type": "User"}}


class TestMixed(unittest.TestCase):
    def test_parser_rejects_unbounded_legacy_arbitrary_or_unauthenticated(self):
        for job in ({"action": "mixed_status"}, {"action": "mixed_preflight"},
                    {"action": "mixed_experiment", "seconds": 600},
                    {"action": "mixed_stop", "job": 3},
                    {"action": "mixed_inspect", "job": 3},
                    {"action": "mixed_evaluate", "job": 3, "panel": "a12"}):
            self.assertEqual(d.parse_job(comment(job), NOW), job)
        for job in ({"action": "mixed_experiment", "seconds": 601},
                    {"action": "mixed_experiment", "seconds": True},
                    {"action": "mixed_experiment", "seconds": 600, "source": "baseline"},
                    {"action": "mixed_experiment", "seconds": 600, "ascensions": [[0, 1]]},
                    {"action": "mixed_experiment", "seconds": 600, "command": "sh"},
                    {"action": "mixed_evaluate", "job": 3, "panel": "../x"},
                    {"action": "mixed_evaluate", "job": -1, "panel": "a0"},
                    {"action": "mixed_stop", "job": True},
                    {"action": "experiment", "seconds": 600},
                    {"action": "authorize"}, {"action": "mixed_authorize"},
                    {"action": "deploy", "commit": "a"*40}):
            self.assertIsNone(d.parse_job(comment(job), NOW))
        c = comment({"action": "mixed_stop", "job": 7})
        c["body"] = d.v2.PREFIX + '{"action":"mixed_stop","job":7,"job":8}'
        self.assertIsNone(d.parse_job(c, NOW))
        c = comment({"action": "mixed_stop", "job": 7})
        c["user"]["login"] = "other"
        self.assertIsNone(d.parse_job(c, NOW))
        self.assertIsNone(d.parse_job(comment({"action": "mixed_status"}), NOW+dt.timedelta(seconds=601)))

    def test_config_fixed_mix_and_exclusions(self):
        root = Path("/tmp/example")
        names = {"panel-a.json": "a"}
        c = {"episodes": {**deepcopy(d.MIX), "seeds":"rng"}, "sampling_file":"sampling.json",
             "run_root": str(root / "runs"), "required_eval_panels": ["panel-a.json"], "duration_s":600,
             "actor":{"reset_flags":795}, "vocab":"host", "catalog":"host",
             "hosts": {"real": True, "real_config":"configs/hosts/linux_lowmem.toml"}}
        d.config_allowed(c, names, root)
        for k, v in (("required_eval_panels", []), ("duration_s",601), ("migrate_calc", True),
                     ("sampling_file", "../sampling.json"), ("run_root","/tmp/other"),
                     ("learner", {"allow_ppo_config_change": True})):
            clone = deepcopy(c); clone[k] = v
            with self.assertRaises(ValueError):
                d.config_allowed(clone, names, root)
        for k,v in (("lineup_ascensions", [["IRONCLAD", [[1, 1]]]]), ("ascensions", [[0,1]]), ("seeds","host")):
            clone = deepcopy(c); clone["episodes"][k] = v
            with self.assertRaises(ValueError):
                d.config_allowed(clone, names, root)

    def test_source_config_disables_historical_ppo_override_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "review"
            source = Path(td) / "historical"
            source.mkdir()
            names = {"panel-a.json": "a"}
            historical = {"run_name": source.name, "episodes": {**deepcopy(d.MIX), "seeds": "rng"},
                          "actor": {"reset_flags": 795}, "vocab": "host", "catalog": "host",
                          "hosts": {"real": True, "real_config": "configs/hosts/linux_lowmem.toml"},
                          "learner": {"allow_ppo_config_change": True, "micro_tokens": 64},
                          "ppo": {"ema_decay": 0.99}, "resume_from": "", "max_updates": None}
            config = source / "config.json"
            config.write_text(json.dumps(historical))
            original = config.read_bytes()
            with patch.object(d, "SOURCE", source), patch.object(d.v3, "last_event"):
                c = d.source_config(root, names)
                self.assertIs(c["learner"]["allow_ppo_config_change"], False)
                self.assertEqual(c["learner"]["micro_tokens"], historical["learner"]["micro_tokens"])
                self.assertEqual(c["ppo"], historical["ppo"])
                self.assertEqual(config.read_bytes(), original)
                c["learner"]["allow_ppo_config_change"] = True
                with self.assertRaisesRegex(ValueError, "override"):
                    d.config_allowed(c, names, root)
                historical["resume_from"] = "other.pt"
                config.write_text(json.dumps(historical))
                with self.assertRaisesRegex(ValueError, "override"):
                    d.source_config(root, names)

    def test_inflight_v3_and_v4_block(self):
        with tempfile.TemporaryDirectory() as td:
            state = Path(td)
            for name in ("training-v3", d.PROFILE):
                p=state/name; p.mkdir()
                d.check_no_inflight(state)
                (p/"inflight.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "inflight"):
                    d.check_no_inflight(state)
                (p/"inflight.json").unlink()

    def test_panel_aliases_and_legacy_names_valid_but_alias_duplicates_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            file=Path(td)/"upstream.json"
            obj={"name":"legacy-strack-name","lineups":["IRONCLAD"],"ascensions":[10],"seeds":["OOOOOOOOOOOI"]}
            file.write_text(json.dumps(obj))
            self.assertEqual(d.panel_data(file), obj)
            obj["seeds"].append("000000000001")
            file.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                d.panel_data(file)

    def test_panel_union_copies_membership_and_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            prod, audit, root = [Path(td)/n for n in ("prod","audit","review")]
            for r in (prod,audit,root):
                (r/"eval/panels").mkdir(parents=True)
            names={"a0":"a0.json", "a12":"a12.json"}
            shapes={"a0":(1,[0]),"a12":(1,[1,2])}
            a0={"name":"a0","lineups":["IRONCLAD"],"ascensions":[0],"seeds":["000000000001"]}
            a12={"name":"a12","lineups":["IRONCLAD"],"ascensions":[1,2],"seeds":["000000000002"]}
            for r,name,data in [(prod,"a0.json",a0),(audit,"a12.json",a12),(root,"a0.json",a0)]:
                (r/"eval/panels"/name).write_text(json.dumps(data))
            with patch.multiple(d, PROD=prod,AUDIT=audit,PANEL_NAMES=names,PANEL_SHAPES=shapes):
                with self.assertRaises(ValueError):
                    d.panel_manifest(root)
                (root/"eval/panels/a12.json").write_text(json.dumps(a12))
                manifest, origins=d.panel_snapshot(root)
                self.assertEqual(set(manifest),{"a0.json","a12.json"})
                self.assertEqual(set(origins["prod"]), {"a0.json"})
                (prod/"eval/panels/a12.json").write_text(json.dumps(a12))
                self.assertNotEqual(d.panel_snapshot(root), (manifest, origins))
                a12["seeds"]=["000000000003"]
                (audit/"eval/panels/a12.json").write_text(json.dumps(a12))
                with self.assertRaisesRegex(ValueError,"different contents"):
                    d.panel_manifest(root)

    def test_sampling_monitor_rejects_changed_and_disappeared(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            a={"run":root,"kind":"experiment","started":1000}
            with patch.object(d.time,"monotonic",return_value=1010):
                d.sample_monitor(a)
                (root/"sampling.json").write_text(json.dumps(d.MIX))
                active={**deepcopy(d.MIX),"version":1,"effective_lineup_ascensions":[["IRONCLAD",d.MIX["ascensions"]]]}
                (root/"sampling.active.json").write_text(json.dumps(active))
                d.sample_monitor(a)
                active["version"]=2
                (root/"sampling.active.json").write_text(json.dumps(active))
                with self.assertRaisesRegex(ValueError,"sampling changed"):
                    d.sample_monitor(a)
                (root/"sampling.active.json").unlink()
                with self.assertRaisesRegex(ValueError,"telemetry missing"):
                    d.sample_monitor(a)

    def test_stop_waits_for_destination_and_fault_precedence(self):
        with tempfile.TemporaryDirectory() as td:
            run=Path(td)/"run"
            a={"stop":run/"STOP"}
            d.request_stop(a)
            self.assertFalse(run.exists())
            run.mkdir()
            d.request_stop(a)
            self.assertTrue(a["stop"].is_file())
            d.request_stop(a,"fault")
            self.assertTrue(a["safety_fault"])
            a["stop"].unlink()
            target=run/"untouched"; target.write_text("protected")
            a["stop"].symlink_to(target)
            with self.assertRaises((OSError,ValueError)):
                d.request_stop(a)
            self.assertEqual(target.read_text(),"protected")

    def test_failed_sensor_or_deadline_latches_even_after_remote(self):
        for failure in ("sensor","deadline","panel"):
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)
                p={"panels":{}, "panel_origins":{}}
                a={"stop":path/"STOP","kind":"evaluate","root":path,"p":p,"deadline":100}
                d.request_stop(a)
                with patch.object(d.v2,"temperatures",side_effect=ValueError("sensor") if failure=="sensor" else None), \
                     patch.object(d,"panel_snapshot",return_value=({"new":"x"}, {}) if failure=="panel" else ({},{})), \
                     patch.object(d.time,"monotonic",return_value=101 if failure=="deadline" else 99):
                    d.monitor_tick(a,threading.Event())
                self.assertTrue(a["safety_fault"])
                self.assertTrue(a["stop"].is_file())
                a["proc"]=MagicMock(returncode=0)
                with self.assertRaises(ValueError):
                    d.finish(path,a)

    def test_episodes_reject_excluded_alias_and_missing_ascension(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); run=root/"run"; run.mkdir()
            panels=root/"eval/panels"; panels.mkdir(parents=True)
            p={"name":"legacy","lineups":["IRONCLAD"],"ascensions":[0],"seeds":["OOOOOOOOOOOI"]}
            (panels/"legacy.json").write_text(json.dumps(p))
            rows=[{"lineup":"IRONCLAD","ascension":a,"seed":f"{a+5:012}","result":"win"} for a in (0,1,2)]
            log=run/"episodes.jsonl"; log.write_text("\n".join(json.dumps(x) for x in rows))
            self.assertEqual(d.verify_episodes(run,root,{"legacy.json":"x"}),{0:1,1:1,2:1})
            rows[1]["seed"]="000000000001"; log.write_text("\n".join(json.dumps(x) for x in rows))
            with self.assertRaises(ValueError):
                d.verify_episodes(run,root,{"legacy.json":"x"})

if __name__ == "__main__":
    unittest.main()
