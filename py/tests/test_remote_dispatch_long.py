"""Synthetic receipt/worker tests. Never contact Github, real game, or ROCm."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import remote_dispatch_v4 as d
from test_remote_dispatch_v4 import comment, NOW


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    path.chmod(0o600)


def write_rows(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


class TestLong(unittest.TestCase):
    def setUp(self):
        old_umask=os.umask(0o077); self.addCleanup(os.umask,old_umask)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "mixed"
        self.private = Path(self.temp.name) / d.PROFILE
        self.private.mkdir(mode=0o700)
        self.panels = {"a0":"a0.json", "a12":"a12.json"}
        self.shapes = {"a0":(2,[0]), "a12":(2,[1,2])}
        for field, value in [("PANEL_NAMES", self.panels), ("PANEL_SHAPES", self.shapes)]:
            p = patch.object(d, field, value); p.start(); self.addCleanup(p.stop)
        self.ids = {"duration":11, "stop":12, "a0":21, "a12":22}
        panels = {}
        for i, (name, filename) in enumerate(self.panels.items()):
            file = self.root / "eval/panels" / filename
            write(file, {"name":name, "lineups":["IRONCLAD"], "ascensions":self.shapes[name][1],
                         "seeds":[f"{100+i*2+j:012}" for j in range(2)]})
            panels[filename] = d.v2.sha(file)
        self.cfg = self.private / "config.json"
        self.config = {"run_name":"mixed-v4-baseline-template",
                       "episodes":{**deepcopy(d.MIX),"seeds":"rng"},
                       "sampling_file":"sampling.json","required_eval_panels":sorted(panels),
                       "run_root":str(self.root/"runs"),"duration_s":600,
                       "actor":{"reset_flags":795},"vocab":"host","catalog":"host",
                       "tokenizer":{"mask_reward_relic_before_card":True},
                       "hosts":{"real":True,"real_config":"configs/hosts/linux_lowmem.toml"}}
        write(self.cfg, self.config)
        self.p = {"panels":panels, "baseline_sha":"a"*64, "hashes":{"vocab_hash":41,"catalog_hash":51}}
        write(self.private/"profile.json", self.p)
        self.before = {"checkpoint_sha":self.p["baseline_sha"],"version":d.VERSION,"updates":500,
                       "samples_seen":12345,"reset_flags":795,**self.p["hashes"]}
        self.afters = {}
        for jid, reason in [(11,"duration"), (12,"stop_file")]:
            run = self.root/"runs"/f"mixed-dispatch-{jid}"
            ckpt = run/"ckpt"/"latest.pt"
            ckpt.parent.mkdir(parents=True)
            ckpt.write_bytes(f"dummy checkpoint {jid}".encode())
            after = {**self.before,"version":d.VERSION+5,"updates":505,"samples_seen":12999,
                     "checkpoint_sha":d.v2.sha(ckpt)}
            self.afters[jid]=after
            write(self.private/f"preflight-{jid}.json", self.before)
            write(self.private/f"after-{jid}.json", after)
            write(self.private/f"config-{jid}.json",{**self.config,"run_name":run.name,
                  "duration_s":600,"seed":jid%(2**31-1)})
            write(self.private/f"verified-{jid}.json",{"sha":after["checkpoint_sha"],"version":after["version"],
                  "reason":reason,"episode_counts":{"0":1,"1":1,"2":1}})
            write(run/"sampling.json",d.MIX)
            write(run/"sampling.active.json",{**d.MIX,"version":1,
                  "effective_lineup_ascensions":[["IRONCLAD",d.MIX["ascensions"]]]})
            write_rows(run/"episodes.jsonl",[{"lineup":"IRONCLAD","ascension":asc,"seed":f"{200+asc:012}",
                                             "result":"win"} for asc in range(3)])
            stop = 610 if reason=="duration" else 190
            write_rows(run/"metrics.jsonl",[
                {"kind":"event","what":"start","elapsed":1},
                {"kind":"checkpoint","reason":"final","path":str(ckpt),"elapsed":stop-1,
                 **{k:after[k] for k in ("version","updates","samples_seen")}},
                {"kind":"event","what":"stop","reason":reason,"code":0,"elapsed":stop}])
        for name in self.panels:
            self.make_eval(name)

    def make_eval(self,name):
        eid=self.ids[name]
        src=self.afters[11]
        panel=d.read_json(self.root/"eval/panels"/self.panels[name])
        eps=[{"seed":s,"lineup":"IRONCLAD","ascension":a,"result":"win" if j==0 else "loss"}
             for j,s in enumerate(panel["seeds"]) for a in panel["ascensions"]]
        groups={"all":eps}
        for a in panel["ascensions"]:
            groups[f"IRONCLAD|A{a}"]=[x for x in eps if x["ascension"]==a]
        summary={g:{"n":len(es),"wins":sum(x["result"]=="win" for x in es),
                    "win_rate":sum(x["result"]=="win" for x in es)/len(es),"failures":{}} for g,es in groups.items()}
        policy={"kind":"checkpoint","backend":"real","mode":"greedy","temperature":0.0,"weights":"ema",
                "version":src["version"],"checkpoint_sha256":src["checkpoint_sha"],"reset_flags":795,
                "max_episode_decisions":0,"mask_reward_relic_before_card":True,**self.p["hashes"]}
        keys=sorted((x["seed"],x["lineup"],x["ascension"]) for x in eps)
        keysha=hashlib.sha256(json.dumps(keys,separators=(",",":")).encode()).hexdigest()
        n=len(eps)
        raw={"panel":name,"policy":policy,"partial":False,"stop_reason":"complete","expected_episodes":n,
             "completed_episodes":n,"summary":summary,"episodes":eps,"expected_key_sha256":keysha}
        path = self.private/"eval-results"/name/f"mixed-dispatch-eval-{eid}.json"
        write(path,raw)
        write(self.private/f"eval-{eid}.json",{**src,"partial":False,"stop_reason":"complete","strict_verified":True,
              "completed":n,"expected":n,"panel_sha":self.p["panels"][self.panels[name]],"summary":summary})
        write(self.private/f"eval-verified-{eid}.json", {"source":11,"panel":name,"version":src["version"],
                                                       "sha":src["checkpoint_sha"]})
        return path

    def accept(self):
        return d.acceptance(self.root,self.private,self.p,self.cfg,self.ids)

    def test_exact_command_and_duration(self):
        self.assertEqual(d.parse_job(comment({"action":"mixed_long","seconds":36000}),NOW),
                         {"action":"mixed_long","seconds":36000})
        for secs in (600,35999,36001,True,36000.0):
            self.assertIsNone(d.parse_job(comment({"action":"mixed_long","seconds":secs}),NOW))
        self.assertIsNone(d.parse_job(comment({"action":"mixed_long","seconds":36000,"job":11}),NOW))
        cfg={**self.config,"duration_s":36000}
        with self.assertRaises(ValueError): d.config_allowed(cfg,self.p["panels"],self.root)
        d.config_allowed(cfg,self.p["panels"],self.root,long_job=True)
        with self.assertRaises(ValueError):
            d.config_allowed({**cfg,"eval":{"enabled":True}},self.p["panels"],self.root,long_job=True)

    def test_acceptance_source_is_exact_timed_pilot_not_stop_pilot(self):
        permit,ck = self.accept()
        self.assertEqual(permit["source_sha"],self.afters[11]["checkpoint_sha"])
        self.assertEqual(ck.parent.parent.name,"mixed-dispatch-11")
        self.assertEqual(permit["scores"]["a0"]["wins"],1)
        self.assertEqual(permit["scores"]["a12"]["episodes"],4)
        with self.assertRaises(ValueError):
            d.acceptance(self.root,self.private,self.p,self.cfg,{**self.ids,"duration":12,"stop":11})

    def test_evaluation_tamper_and_partial_are_rejected(self):
        for mut in (lambda r:r.update(partial=True),
                    lambda r:r["policy"].update(max_episode_decisions=10),
                    lambda r:r["summary"]["all"].update(wins=0),
                    lambda r:r["episodes"][0].update(seed="999999999999"),
                    lambda r:r["policy"].update(checkpoint_sha256="b"*64)):
            path=self.make_eval("a0")
            raw=d.read_json(path);mut(raw);write(path,raw)
            with self.assertRaises(ValueError): self.accept()
        self.make_eval("a0"); self.accept()

    def test_final_checkpoint_stale_or_faulty_rejected(self):
        run=self.root/"runs"/"mixed-dispatch-11"
        metrics=run/"metrics.jsonl"
        rows=[json.loads(x) for x in metrics.read_text().splitlines()]
        original=deepcopy(rows)
        for mut in (lambda r:r[1].update(version=1),lambda r:r[2].update(elapsed=599),
                    lambda r:r[2].update(code=1),lambda r:r.insert(1,{"kind":"event","what":"fatal"}),
                    lambda r:r.insert(1,deepcopy(r[1]))):
            rows=deepcopy(original);mut(rows);write_rows(metrics,rows)
            with self.assertRaises(ValueError):self.accept()
        write_rows(metrics,original)
        (run/"FAILED.json").write_text("{}")
        with self.assertRaises(ValueError):self.accept()
        (run/"FAILED.json").unlink()
        (run/"ckpt"/"latest.pt").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.accept()

    def test_local_authorization_and_non_replay(self):
        state=self.private.parent
        baseline=self.private/"baseline.pt"
        expected=(self.root,self.private,self.p,self.cfg,baseline)
        with patch.object(d,"profile_files",return_value=expected),patch.object(d,"process_active",return_value=False), \
             patch.object(d,"resources"),patch.object(d,"long_disk"),patch.object(d.v3,"boot_check"), \
             patch.object(d,"invoke",side_effect=lambda root,cfg,ck,result,**kwargs:(write(result,self.afters[11]) or self.afters[11])), \
             patch.object(d.v2,"temperatures"),patch.object(d,"preflight",return_value=(*expected,self.before)), \
             patch.object(d.subprocess,"Popen",return_value=MagicMock()) as launch:
            # A remote command alone cannot issue the local permit.
            with self.assertRaises((ValueError,FileNotFoundError)):d.prepare_long(state,{"action":"mixed_long","seconds":36000},44)
            d.authorize_long(state,self.ids)
            launch.assert_not_called()
            permit,snapshot=d.verify_long_permit(self.root,self.private,self.p,self.cfg)
            self.assertEqual(snapshot.stat().st_mode & 0o777,0o400)
            with patch.object(d.time,"time",return_value=permit["expires_at"]):
                with self.assertRaisesRegex(ValueError,"expired"):d.verify_long_permit(self.root,self.private,self.p,self.cfg)
            with patch.object(d,"_worker_fingerprints",return_value={"changed":"x"}):
                with self.assertRaisesRegex(ValueError,"changed"):d.verify_long_permit(self.root,self.private,self.p,self.cfg)
            a=d.prepare_long(state,{"action":"mixed_long","seconds":36000},44)
            self.assertTrue(a["long_job"]);self.assertEqual(a["seconds"],36000)
            self.assertIn(str(snapshot),launch.call_args.args[0]);self.assertIn("36000",launch.call_args.args[0])
            self.assertTrue((self.private/d.LONG_USED).exists())
            self.assertTrue((self.private/"inflight.json").exists())
            with self.assertRaises(ValueError):d.verify_long_permit(self.root,self.private,self.p,self.cfg)
            with self.assertRaises(ValueError):d.authorize_long(state,self.ids)
            launch.assert_called_once()

    def test_fault_drain_keeps_requesting_scoped_stop(self):
        run=self.root/"runs"/"mixed-dispatch-11"
        a={"stop":run/"STOP","proc":MagicMock()}
        a["proc"].poll.side_effect=[None,None,0]
        with patch.object(d.time,"sleep") as sleep:
            d.drain_faulted(a)
        self.assertTrue(a["safety_fault"])
        self.assertTrue(a["stop"].is_file())
        self.assertEqual(sleep.call_count,2)

    def test_stall_missing_telemetry_disk_fault(self):
        run=self.root/"runs"/"mixed-dispatch-11"
        m=run/"metrics.jsonl"
        a={"root":self.root,"private":self.private,"run":run,"started":100,"before":self.before}
        with patch.object(d,"long_disk"),patch.object(d.time,"monotonic",return_value=200):
            write_rows(m,[{"kind":"learner","version":d.VERSION+1,"samples_seen":12346}])
            d.check_long_progress(a)
            self.assertEqual(a["last_progress_at"],200)
            # Heartbeats and repeated counters cannot reset stall time.
            with m.open("a") as f:f.write('{"kind":"heartbeat"}\n')
            d.check_long_progress(a)
        with patch.object(d,"long_disk"),patch.object(d.time,"monotonic",return_value=801):
            with self.assertRaisesRegex(ValueError,"stalled"):d.check_long_progress(a)
            m.unlink()
            with self.assertRaisesRegex(ValueError,"disappeared"):d.check_long_progress(a)
        with patch.object(d,"long_disk",side_effect=ValueError("disk")):
            with self.assertRaisesRegex(ValueError,"disk"):d.check_long_progress(a)


if __name__ == "__main__":
    unittest.main()
