#!/usr/bin/env python3
"""Mission018 integration: corrected controller + GF180 replay/adapter.

Offline only, 0 GF180 sims. Live launches disabled: experiment_fn is a
counting fake; adapter launcher is CountingFakeLauncher.
"""
import hashlib, json, sys, tempfile, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
M018 = HERE.parent
sys.path.insert(0, str(M018 / "controller"))
sys.path.insert(0, str(M018 / "replay"))
sys.path.insert(0, str(M018 / "adapter"))
import recovery_controller as rc
import replay018
from gf180_adapter import GF180Adapter, CountingFakeLauncher

GOAL = {"metric": "absmean_plus_3sigma_uv", "direction": "le", "threshold": 500}

def replay_obs():
    rep = replay018.replay(*replay018.load_frozen(),
                           permission={"disposition": "cleared"},
                           evidence_complete=True)
    hot = rep["per_corner"]["ff125"]
    return rep, {"status": "FAIL", "metric_value": hot["absmean_plus_3sigma_uv"],
                 "defects": ["ff125 |mean|+3sigma 714.79uV exceeds 500uV gate",
                             "seeds 105 and 109 exceed max gate"],
                 "evidence_complete": True, "permissions_cleared": True}

class TestIntegration018(unittest.TestCase):
    def test_module_identity(self):
        p = Path(rc.__file__).resolve()
        self.assertIn("mission018", str(p))
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        print("controller", p, h)
        self.assertEqual(h, "e3360bde2fec198107fcd3b57e926bdc6b928e28ab322efe56d92282e3f68d47")

    def test_replay_fail_not_pass_and_stop_blocks_after_restart(self):
        rep, obs = replay_obs()
        self.assertEqual(rep["verdict"], "FAIL")
        self.assertEqual(rep["level"].split()[0], "SUMMARY_REPLAY")
        calls, vcalls = [], []
        def verifier(o):
            vcalls.append(1)
            return {"passed": False, "method": "replay018 independent SUMMARY_REPLAY"}
        def exp(strategy):
            calls.append(strategy["name"])
            # optimistic passing metric but missing permission -> owner stop
            return {"status": "OK", "metric_value": 400, "cost_sims": 1,
                    "evidence_complete": True, "permissions_cleared": False}
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "ckpt.json")
            ctl = rc.RecoveryController(GOAL, strategies=[
                {"name": n, "params": {}, "cost_sims": 1} for n in ("A", "B")],
                max_sims=4, verifier=verifier, checkpoint_path=path)
            first = ctl.run(obs, exp)
            self.assertEqual(first["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(calls, ["A"])
            v_after_first = len(vcalls)
            # same object, run(None) and fresh passing observation
            for initial in (None, {"status": "OK", "metric_value": 100,
                                   "evidence_complete": True,
                                   "permissions_cleared": True}):
                r = ctl.run(initial, exp)
                self.assertEqual(r["status"], "ESCALATED_OWNER_GATE")
                self.assertEqual(calls, ["A"])
                self.assertEqual(len(vcalls), v_after_first)
            # restart from checkpoint
            ctl2 = rc.RecoveryController.resume(path, verifier=verifier)
            r = ctl2.run(None, exp)
            self.assertEqual(r["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(calls, ["A"])
            self.assertEqual(r["sims_spent"], first["sims_spent"])
            self.assertEqual(r["goal"]["threshold"], 500)

    def test_adapter_gate_blocks_dispatch_after_restart(self):
        launcher = CountingFakeLauncher()
        with tempfile.TemporaryDirectory() as td:
            state = str(Path(td) / "adapter.json")
            prov = Path(td) / "deck.spice"; prov.write_text("deck\n")
            req = {"name": "diag", "evidence_complete": True,
                   "permission_disposition": "cleared",
                   "measurement": {"name": "D", "unit": "uV"},
                   "provenance": [{"path": str(prov),
                                    "sha256": hashlib.sha256(b"deck\n").hexdigest()}]}
            a1 = GF180Adapter(launcher, max_launches=12, state_path=state,
                              gate_checker=lambda: "cleared")
            # missing permission cannot launch
            bad = dict(req, permission_disposition="pending")
            with self.assertRaises(Exception):
                a1.launch(bad)
            self.assertEqual(launcher.calls, 0)
            # restart with blocked gate: dispatch blocked, budget not reset
            a2 = GF180Adapter(launcher, max_launches=12, state_path=state,
                              gate_checker=lambda: "POR42 owner gate")
            with self.assertRaises(Exception):
                a2.launch(req)
            self.assertEqual(launcher.calls, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
