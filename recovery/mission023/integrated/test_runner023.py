#!/usr/bin/env python3
"""Mission023 acceptance tests (0 sims, counting fakes only).

Run: python3 -B -m unittest test_runner023 -v   (from this dir,
or with this dir on PYTHONPATH from recovery/)
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner023 as R

RID = "check023"
SHA = R.build_manifest(RID)[1]
CLEAR = R.make_permission(RID, SHA)


def stop_perm(**kw):
    p = R.make_permission(RID, SHA, disposition="blocked")
    p.update(kw)
    return p


class StopDelivery(unittest.TestCase):
    def run_partial_then(self, tmp, cut_deck_idx=0, submit=None):
        root = Path(tmp) / "run"
        fake = R.CountingFakeSimulator023()

        def cut(point, name):
            if point == "after_commit" and \
                    name == R.DECKS[cut_deck_idx]["name"]:
                submit(root)
        result = R.run023(root, run_id=RID, permission=CLEAR,
                          simulator=fake, cut_hook=cut)
        return root, fake, result

    def test_active_cli_stop_zero_extra(self):
        with tempfile.TemporaryDirectory() as tmp:
            def submit(root):
                deny = Path(tmp) / "stop.json"
                deny.write_text(json.dumps(stop_perm()))
                r = subprocess.run(
                    [sys.executable, "-B", R.__file__, "--root",
                     str(root), "--run-id", RID,
                     "--permission-file", str(deny)],
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(json.loads(r.stdout)["status"],
                                 "STOP_ACCEPTED")
            root, fake, result = self.run_partial_then(tmp, 0, submit)
            self.assertEqual(result["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(fake.calls, 1)
            again = R.run023(root, run_id=RID, permission=CLEAR,
                             simulator=fake, resume=True)
            self.assertEqual(again["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(fake.calls, 1)

    def test_stop_before_last_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fake, result = self.run_partial_then(
                tmp, 2, lambda root: R.submit_stop(
                    root, RID, stop_perm()))
            self.assertEqual(fake.calls, 3)
            self.assertEqual(result["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(result["decks"][3]["status"], "NOT_RUN")

    def test_stop_during_active_fake_completes_once(self):
        class StoppingFake(R.CountingFakeSimulator023):
            def __call__(self, invocation, raw_path):
                if invocation["position"] == 2:
                    ack = R.submit_stop(
                        Path(raw_path).parents[2], RID, stop_perm())
                    assert ack["status"] == "STOP_ACCEPTED"
                return super().__call__(invocation, raw_path)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            fake = StoppingFake()
            result = R.run023(root, run_id=RID, permission=CLEAR,
                              simulator=fake)
            self.assertEqual(fake.calls, 2)
            self.assertEqual(result["status"], "ESCALATED_OWNER_GATE")

    def test_pin_unavailable_stop_then_stale_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            fake = R.CountingFakeSimulator023()

            def cut(point, name):
                if point == "after_commit":
                    raise R.SimulatedCut()
            with self.assertRaises(R.SimulatedCut):
                R.run023(root, run_id=RID, permission=CLEAR,
                         simulator=fake, cut_hook=cut)
            out = R.run023(root, run_id=RID, permission=stop_perm(),
                           simulator=fake,
                           deck_dir=Path(tmp) / "missing")
            self.assertEqual(out["status"], "ESCALATED_OWNER_GATE")
            out = R.run023(root, run_id=RID, permission=CLEAR,
                           simulator=fake, resume=True)
            self.assertEqual(out["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(fake.calls, 1)

    def test_pending_and_owner_variants(self):
        for perm in (R.make_permission(RID, SHA,
                                       disposition="pending"),
                     stop_perm(requires_owner_approval=True),
                     stop_perm(owner_gates=["POR42"])):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "run"
                ack = R.submit_stop(root, RID, perm)
                self.assertEqual(ack["status"], "STOP_ACCEPTED")
                fake = R.CountingFakeSimulator023()
                out = R.run023(root, run_id=RID, permission=CLEAR,
                               simulator=fake)
                self.assertEqual(out["status"],
                                 "ESCALATED_OWNER_GATE")
                self.assertEqual(fake.calls, 0)

    def test_malformed_unrelated_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            bad = stop_perm()
            bad["scope"] = dict(bad["scope"], run_id="other")
            self.assertNotEqual(
                R.submit_stop(root, RID, bad)["status"],
                "STOP_ACCEPTED")
            self.assertFalse(R._stop_path(root).exists())
            ack1 = R.submit_stop(root, RID, stop_perm())
            ack2 = R.submit_stop(root, RID, stop_perm())
            self.assertEqual(ack1["status"], "STOP_ACCEPTED")
            self.assertEqual(ack2["status"], "STOP_ACCEPTED")
            self.assertEqual(ack1["request_id"], ack2["request_id"])
            other = R.make_permission("other", SHA,
                                      disposition="blocked")
            self.assertEqual(
                R.submit_stop(root, "other", other)["status"],
                "REFUSED_STOP_SCOPE")

    def test_corrupt_stop_storage_blocks_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fake, _ = self.run_partial_then(
                tmp, 0, lambda root: R.submit_stop(
                    root, RID, stop_perm()))
            R._stop_path(root).write_text("{corrupt")
            out = R.run023(root, run_id=RID, permission=CLEAR,
                           simulator=fake, resume=True)
            self.assertIn(out["status"],
                          ("REFUSED_STOP_STATE",
                           "ESCALATED_OWNER_GATE"))
            self.assertEqual(fake.calls, 1)


class MeasurementContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader, cls.ext = R.load_measurement_modules()
        cls.spec = R.DECKS[0]

    def evaluate(self, tmp, mutate=None, title=None, spec=None):
        spec = spec or self.spec
        raw = Path(tmp) / "x.raw"
        raw.write_text(R.make_synthetic_raw(
            spec, spec["stored_target_uv"], title=title))
        ext = self.ext
        if mutate:
            def changed(trace, **kw):
                m = self.ext.extract_from_raw_trace(trace, **kw)
                mutate(m)
                return m
            ext = SimpleNamespace(extract_from_raw_trace=changed)
        R._EVAL_CACHE.clear()
        return R.evaluate_raw(self.reader, ext, spec, raw)

    def test_perturb_each_intermediate_rejected(self):
        mutators = [
            lambda m: m["samples_V"].__setitem__(
                0, m["samples_V"][0] + 0.001),
            lambda m: m["samples_V"].__setitem__(
                2, m["samples_V"][2] + 0.001),
            lambda m: m["sample_times_ns"].__setitem__(
                0, m["sample_times_ns"][0] + 1.0),
            lambda m: m["diffs_V"].__setitem__(
                0, m["diffs_V"][0] + 0.001),
            lambda m: m["dx_uv"].__setitem__(0, m["dx_uv"][0] + 1),
            lambda m: m["pair_avg_uv"].__setitem__(
                0, m["pair_avg_uv"][0] + 1),
            lambda m: m.__setitem__("D_uv", m["D_uv"] + 1),
        ]
        for mutate in mutators:
            with tempfile.TemporaryDirectory() as tmp:
                m = self.evaluate(tmp, mutate)
                self.assertEqual(m["status"], "INVALID", m)

    def test_deck_title_accepted_swapped_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = self.evaluate(tmp, title=self.spec["name"])
            self.assertEqual(m["status"], "OK")
            self.assertEqual(R.verdicts_for(self.spec, m)[:2],
                             ("PASS", "FAIL"))
            m = self.evaluate(tmp, title=R.DECKS[1]["name"])
            self.assertEqual(m["status"], "INVALID")

    def test_edges_single_rule(self):
        spec = R.DECKS[3]  # stored 86.84, pair mean 86.835
        for d, expect in ((81.84, "PASS"), (91.84, "PASS"),
                          (81.838, "FAIL_NONREPRODUCTION"),
                          (91.838, "PASS"),
                          (81.839, "FAIL_NONREPRODUCTION")):
            m = {"status": "OK", "D_uv": d, "errors": []}
            self.assertEqual(R.verdicts_for(spec, m)[0], expect, d)

    def test_full_run_receipt_retains_12_samples_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            fake = R.CountingFakeSimulator023()
            out = R.run023(root, run_id=RID, permission=CLEAR,
                           simulator=fake)
            self.assertEqual(out["status"],
                             "REPRODUCTION_PASS_CIRCUIT_FAIL")
            self.assertEqual(fake.calls, 4)
            for spec in R.DECKS:
                receipt = json.loads(
                    R._artifact_paths(root, spec)[3].read_text())
                meas = receipt["measurement_result"]
                self.assertEqual(len(meas["samples_V"]), 12)
                self.assertEqual(len(meas["sample_times_ns"]), 12)
                self.assertEqual(len(meas["dx_uv"]), 8)
                self.assertEqual(len(meas["pair_avg_uv"]), 4)
            out = R.run023(root, run_id=RID, permission=CLEAR,
                           simulator=fake, resume=True)
            self.assertEqual(fake.calls, 4)
            self.assertEqual(out["fake_calls_this_entry"], 0)


if __name__ == "__main__":
    unittest.main()
