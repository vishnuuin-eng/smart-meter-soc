#!/usr/bin/env python3
"""Mission019 runner integration tests (unittest, offline, 0 sims).

Exact command:
  cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery
  PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
      -s mission019/runner -p 'test_runner019.py' -v
or:
  PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/test_runner019.py

Uses mission019 replay/adapter/controller modules by path.  Only if a
mission019 module is missing does it explicitly enable the runner's
reported 018 fallback (printed in setUpModule) so the runner logic
itself stays testable; with all 019 modules present no fallback is used.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
sys.path.insert(0, str(HERE))
import gf180_runner019 as runner  # noqa: E402

M019_PRESENT = all(p.is_file() for p in runner.MODULE_PATHS_019.values())
FALLBACK = not M019_PRESENT
PASS_VERDICTS = ("OFFLINE_FAKE_CONTROL_PASS", "VERIFIED_PASS",
                 "UNVERIFIED_PASS")


def setUpModule():
    print(f"mission019 modules present: {M019_PRESENT}; "
          f"explicit 018 fallback: {FALLBACK}")


class Runner019Test(unittest.TestCase):
    def run_runner(self, td=None, **config):
        config.setdefault("allow_fallback_018", FALLBACK)
        if td is not None:
            config.setdefault("checkpoint_path",
                              str(Path(td) / "ckpt.json"))
            config.setdefault("adapter_state_path",
                              str(Path(td) / "adapter_state.json"))
        return runner.run_offline(config)

    def assert_not_pass(self, rep):
        self.assertNotIn(rep["verdict"], PASS_VERDICTS, rep)
        self.assertFalse(rep["qualified"], rep)
        self.assertFalse(rep["adopted"], rep)
        self.assertEqual(rep["real_sims_spent"], 0, rep)

    # ---------------------------------------------------------- end to end
    def test_offline_end_to_end_fake_control(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="control")
        self.assertEqual(rep["verdict"], "OFFLINE_FAKE_CONTROL_PASS", rep)
        self.assertEqual(rep["controller_status"], "VERIFIED_PASS")
        self.assertEqual(rep["fake_calls"], 1)
        self.assertEqual(rep["fallback_018"], FALLBACK)
        self.assertEqual(rep["replay"]["verdict"], "FAIL")  # frozen hot
        self.assertTrue(rep["checker"]["passed"], rep["checker"])
        for corner in ("ff125", "ffm40"):
            self.assertTrue(
                rep["checker"]["per_corner"][corner]
                ["both_metrics_le_500"], corner)
        self.assertFalse(rep["qualified"])  # fake control != qualification

    def test_entry_point_documented(self):
        self.assertEqual(runner.ENTRY_POINT["actual_gf180_runner"],
                         "autonomy016/circuit/scripts/run016.py")
        self.assertIsNone(runner.ENTRY_POINT[
            "existing_controller_adapter_gf180_entry"])

    # ------------------------------------------------------------- gate
    def test_gate_blocked_zero_calls_and_stop_persists_on_resume(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="control", gate="blocked")
            self.assert_not_pass(rep)
            self.assertEqual(rep["fake_calls"], 0, rep)
            self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE", rep)
            # Restart with gate now cleared: stop must persist, no launch.
            rep2 = self.run_runner(td, scenario="control",
                                   gate="cleared", resume=True)
            self.assert_not_pass(rep2)
            self.assertEqual(rep2["fake_calls"], 0, rep2)
            self.assertEqual(rep2["verdict"], "ESCALATED_OWNER_GATE", rep2)

    def test_permission_bypasses_refused_zero_calls(self):
        variants = [
            {"permission": {"disposition": "pending"}},
            {"permission": {"disposition": "blocked"}},
            {"permission": {"disposition": "unknown"}},
            {"permission": {}},
            {"permission": None},
            # contradictory pending + cleared (018 defect)
            {"permission": {"disposition": "pending"},
             "permission_disposition": "cleared"},
            {"permission": {"disposition": "cleared"},
             "permission_status": "UNKNOWN"},
            {"requires_owner_approval": True},
            {"pending_permissions": ["diag"]},
            {"evidence_complete": 1},
        ]
        for cfg in variants:
            with tempfile.TemporaryDirectory() as td:
                rep = self.run_runner(td, scenario="control", **cfg)
            self.assert_not_pass(rep)
            self.assertEqual(rep["fake_calls"], 0, (cfg, rep))
            self.assertTrue(str(rep["verdict"]).startswith("REFUSED"),
                            (cfg, rep))

    # ---------------------------------------------------------- identity
    def test_identity_bypass_request_refused_zero_calls(self):
        for meas in ({"id": "D_pair_mean", "unit": "mV"},
                     {"id": "other_metric", "unit": "uV"},
                     {"unit": "uV"}, {"id": "D_pair_mean"}, {}):
            with tempfile.TemporaryDirectory() as td:
                rep = self.run_runner(td, scenario="control",
                                      measurement=meas)
            self.assert_not_pass(rep)
            self.assertEqual(rep["fake_calls"], 0, (meas, rep))

    def test_identity_bypass_result_charged_not_pass(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="wrong_unit_result")
        self.assert_not_pass(rep)
        self.assertGreaterEqual(rep["fake_calls"], 1, rep)  # charged
        self.assertTrue(any("measurement identity" in e
                            for e in rep["checker"]["errors"]), rep)

    # ------------------------------------------------------ corner limits
    def test_hot_corner_fail_retained(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="hot_fail")
        self.assert_not_pass(rep)
        hot = rep["checker"]["per_corner"]["ff125"]
        self.assertFalse(hot["both_metrics_le_500"], hot)
        self.assertGreater(hot["absmean_plus_3sigma_uv"], 500)
        self.assertGreater(hot["max_abs_uv"], 500)
        self.assertTrue(rep["checker"]["per_corner"]["ffm40"]
                        ["both_metrics_le_500"])

    def test_cold_corner_fail_retained(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="cold_fail")
        self.assert_not_pass(rep)
        cold = rep["checker"]["per_corner"]["ffm40"]
        self.assertFalse(cold["both_metrics_le_500"], cold)
        self.assertTrue(rep["checker"]["per_corner"]["ff125"]
                        ["both_metrics_le_500"])

    def test_optimistic_summary_cannot_pass(self):
        # Producer summary in the fake result claims PASS on hot data.
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="optimistic_summary")
        self.assert_not_pass(rep)
        self.assertTrue(any("optimistic summary" in e
                            for e in rep["checker"]["errors"]), rep)
        # Optimistic summary claim against frozen replay: 0 fake calls.
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(td, scenario="control",
                                  summary_claim="optimistic")
        self.assert_not_pass(rep)
        self.assertEqual(rep["fake_calls"], 0, rep)
        self.assertEqual(rep["verdict"], "REFUSED_REPLAY_REJECTED", rep)

    def test_not_qualified_fixture_never_passes(self):
        # Fixture boolean only, and no pair averages for the independent
        # checker to recompute: adapter NOT_QUALIFIED, runner no pass.
        with tempfile.TemporaryDirectory() as td:
            rep = self.run_runner(
                td, scenario="not_qualified_fixture",
                result_overrides={"pair_rows": [], "metric_value": 400.0})
        self.assert_not_pass(rep)
        self.assertFalse(rep["checker"]["passed"], rep)

    def test_checker_recomputes_from_pair_averages(self):
        # Producer metric/summary claim a pass; pair averages say FAIL.
        req = {"measurement": dict(runner.EXPECTED_MEASUREMENT)}
        rows = runner._rows(runner.HOT_FAIL_D)
        res = {"rc": 0, "evidence_complete": True,
               "permission": {"disposition": "cleared"},
               "measurement": dict(runner.EXPECTED_MEASUREMENT),
               "metric_value": 100.0, "pair_rows": rows,
               "producer_summary": {"verdict": "PASS"}}
        verdict = runner.check_result(req, res)
        self.assertFalse(verdict["passed"], verdict)
        self.assertGreater(verdict["worst_metric_uv"], 500)
        # Omitted seed cannot pass either.
        res2 = dict(res, pair_rows=rows[:-1],
                    producer_summary={"verdict": "FAIL"})
        self.assertFalse(runner.check_result(req, res2)["passed"])

    # --------------------------------------------------------------- live
    def test_live_refused(self):
        rep = self.run_runner(scenario="control", live=True)
        self.assertEqual(rep["verdict"], "REFUSED_LIVE")
        self.assertEqual(rep["fake_calls"], 0)
        with unittest.mock.patch.dict(os.environ,
                                      {"MISSION019_LIVE": "1"}):
            rep = self.run_runner(scenario="control")
        self.assertEqual(rep["verdict"], "REFUSED_LIVE")
        self.assertEqual(rep["fake_calls"], 0)

    def test_cli_offline_control_and_live_refusal(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        cmd = [sys.executable, str(HERE / "gf180_runner019.py"),
               "--offline", "--scenario", "control"]
        if FALLBACK:
            cmd.append("--allow-fallback-018")
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              env=env, cwd=str(REC))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["verdict"],
                         "OFFLINE_FAKE_CONTROL_PASS")
        proc = subprocess.run(
            [sys.executable, str(HERE / "gf180_runner019.py"), "--live"],
            capture_output=True, text=True, env=env, cwd=str(REC))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["verdict"],
                         "REFUSED_LIVE")
        self.assertEqual(json.loads(proc.stdout)["fake_calls"], 0)

    # ------------------------------------------------------------ restart
    def test_crash_restart_stop_persists(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(KeyboardInterrupt):
                self.run_runner(td, scenario="control",
                                fake_outcomes=[KeyboardInterrupt()])
            # Restart: same checkpoint + adapter state, fresh fake.
            rep = self.run_runner(td, scenario="control", resume=True)
            self.assert_not_pass(rep)
            self.assertEqual(rep["fake_calls"], 0, rep)
            self.assertIn("INTERRUPTED", str(rep["verdict"]), rep)


if __name__ == "__main__":
    unittest.main(verbosity=2)
