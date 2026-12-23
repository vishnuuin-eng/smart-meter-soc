#!/usr/bin/env python3
"""Mission019 replay tests (unittest, offline, 0 sims).
Run from a neutral dir:  PYTHONPATH=<mission019/replay> python3 -m unittest test_replay019 -v
"""
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import replay019 as R

OK = dict(permission={"disposition": "cleared"}, evidence_complete=True)
DATA, ERR, _ = R._load_frozen()
assert ERR == [], ERR
LED, RES, DECKS, LOGS = (DATA["ledger"], DATA["results"],
                         DATA["decks"], DATA["logs"])


def supplied(led=LED, res=RES, decks=DECKS, logs=LOGS, claim=None, **kw):
    args = dict(OK); args.update(kw)
    return R.replay_supplied(copy.deepcopy(led), copy.deepcopy(res),
                             dict(decks), dict(logs),
                             summary_claim=claim, **args)


def hot_shifted(delta=250.0):
    res = copy.deepcopy(RES)
    for r in res:
        if r.get("kind") == "paired_mc" and r.get("corner") == "ff125":
            r["pair_avg_uv"] = [x + delta for x in r["pair_avg_uv"]]
            r["D_pair_mean_uv"] = round(sum(r["pair_avg_uv"]) / 4.0, 2)
            r["gate500_pass"] = abs(r["D_pair_mean_uv"]) <= 500
    return res


class TestFrozen(unittest.TestCase):
    def test_frozen_fail_exact_numbers(self):
        rep = R.replay_frozen(**OK)
        self.assertEqual(rep["errors"], [])
        self.assertEqual(rep["verdict"], "FAIL")          # trustworthy FAIL
        self.assertIs(rep["qualified"], False)
        self.assertEqual(rep["evidence_kind"], "FROZEN")
        self.assertEqual(rep["records"], 23)
        self.assertEqual(rep["provenance"]["n_inputs_consumed"], 48)
        hot, cold = rep["per_corner"]["ff125"], rep["per_corner"]["ffm40"]
        self.assertEqual((hot["absmean_plus_3sigma_uv"], hot["max_abs_uv"]),
                         (714.79, 572.86))
        self.assertEqual((cold["absmean_plus_3sigma_uv"], cold["max_abs_uv"]),
                         (481.94, 330.96))
        self.assertFalse(hot["both_metrics_le_500"])
        self.assertTrue(cold["both_metrics_le_500"])
        d = rep["D_uv_by_corner_seed"]
        self.assertEqual(d["ff125"]["105"], -572.86)
        self.assertEqual(d["ff125"]["109"], -548.0125)
        self.assertEqual(d["ffm40"]["105"], 38.09)
        self.assertEqual(d["ffm40"]["109"], 86.835)
        self.assertEqual(rep["exceeding_seeds_ff125"], [105, 109])
        self.assertEqual(rep["subset_seeds101_105"]["ffm40"]
                         ["absmean_plus_3sigma_uv"], 570.40)
        self.assertEqual(rep["uniform_shift_incompatibility_uv"], 196.73)
        self.assertEqual(rep["nominal_core1125"]["D_uv"], -372.42)
        self.assertFalse(rep["nominal_core1125"]["in_mc_stats"])
        self.assertEqual(rep["context_frozen"]["afe_optionC_shortfall_um2"],
                         8217)
        self.assertEqual(rep["sims_spent_mission019_replay"], 0)

    def test_identical_supplied_matches_frozen_fail(self):
        rep = supplied()
        self.assertEqual((rep["verdict"], rep["errors"]), ("FAIL", []))


class TestSubstitutionRejected(unittest.TestCase):
    def test_plus250_mutation_rejected(self):
        # The exact Mission018 defect: consistent pair_avg/D/flag shift.
        rep = supplied(res=hot_shifted(250.0))
        self.assertEqual(rep["verdict"], "REJECTED")
        self.assertIs(rep["qualified"], False)
        self.assertTrue(any("substitution" in e for e in rep["errors"]))

    def test_omitted_seed_rejected(self):
        for name in ("pair_core125_s109_ff125", "pair_core125_s105_ffm40"):
            rep = supplied(led=[e for e in LED if e["name"] != name],
                           res=[r for r in RES if r["name"] != name])
            self.assertEqual(rep["verdict"], "REJECTED", name)

    def test_duplicate_rejected(self):
        res = copy.deepcopy(RES); res.append(copy.deepcopy(RES[0]))
        self.assertEqual(supplied(res=res)["verdict"], "REJECTED")
        decks = dict(DECKS); decks["extra_deck"] = DECKS[NAMES0]
        self.assertEqual(supplied(decks=decks)["verdict"], "REJECTED")

    def test_changed_unit_rejected(self):
        res = copy.deepcopy(RES)
        for r in res:
            r["pair_avg_mV"] = [x / 1000 for x in r.pop("pair_avg_uv")]
            r["D_pair_mean_mV"] = r.pop("D_pair_mean_uv") / 1000
        self.assertEqual(supplied(res=res)["verdict"], "REJECTED")
        # Synthetic path must also catch the unit change structurally.
        rep = R.replay_synthetic(copy.deepcopy(LED), res, dict(DECKS),
                                 dict(LOGS), **OK)
        self.assertEqual(rep["verdict"], "REJECTED")

    def test_mismatched_deck_rejected(self):
        decks = dict(DECKS)
        decks["pair_core125_s105_ff125"] = DECKS["pair_core125_s105_ffm40"]
        self.assertEqual(supplied(decks=decks)["verdict"], "REJECTED")
        decks2 = dict(DECKS); del decks2["pair_core125_s109_ff125"]
        self.assertEqual(supplied(decks=decks2)["verdict"], "REJECTED")
        logs = dict(LOGS)
        logs["pair_core125_s105_ff125"] = LOGS["pair_core125_s106_ff125"]
        self.assertEqual(supplied(logs=logs)["verdict"], "REJECTED")

    def test_disk_substitution_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rec = Path(td)
            shutil.copytree(R.REC / "autonomy016" / "circuit",
                            rec / "autonomy016" / "circuit")
            (rec / "mission017" / "chopper").mkdir(parents=True)
            shutil.copy(R.REC / R.VERIFIER_REL, rec / R.VERIFIER_REL)
            p = rec / "autonomy016/circuit/results.json"
            p.write_text(json.dumps(hot_shifted(250.0)))
            rep = R.replay_frozen(rec_root=rec, **OK)
            self.assertEqual(rep["verdict"], "REJECTED")
            self.assertTrue(any("substituted" in e for e in rep["errors"]))

    def test_manifest_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            man = json.loads(R.MANIFEST_PATH.read_text())
            man["inputs"][1]["sha256"] = "0" * 64   # re-pin attempt
            p = Path(td) / "frozen_manifest.json"
            p.write_text(json.dumps(man, indent=1) + "\n")
            rep = R.replay_frozen(manifest_path=p, **OK)
            self.assertEqual(rep["verdict"], "REJECTED")
            self.assertTrue(any("manifest" in e for e in rep["errors"]))

    def test_verifier_hash_checked_before_import(self):
        calls = []
        orig_exec, orig_hash = R._exec_verifier, R.VERIFIER_SHA256
        R._exec_verifier = lambda b, p: calls.append(p) or orig_exec(b, p)
        try:
            R.VERIFIER_SHA256 = "f" * 64            # pinned-hash mismatch
            rep = R.replay_frozen(**OK)
            self.assertEqual(rep["verdict"], "REJECTED")
            self.assertEqual(calls, [])             # never imported
            R.VERIFIER_SHA256 = orig_hash
            rep = R.replay_frozen(**OK)
            self.assertEqual(rep["verdict"], "FAIL")
            self.assertEqual(len(calls), 1)         # imported after check
        finally:
            R._exec_verifier, R.VERIFIER_SHA256 = orig_exec, orig_hash


NAMES0 = R.NAMES[0]


class TestClaimsPermissionSynthetic(unittest.TestCase):
    def test_optimistic_summary_rejected(self):
        self.assertEqual(R.replay_frozen(summary_claim="PASS", **OK)
                         ["verdict"], "REJECTED")
        claim = {"verdict": "SUMMARY_REPLAY_SCREEN_PASS",
                 "per_corner": {"ff125": {"absmean_plus_3sigma_uv": 480.0}}}
        self.assertEqual(R.replay_frozen(summary_claim=claim, **OK)
                         ["verdict"], "REJECTED")
        self.assertEqual(R.replay_frozen(summary_claim={"verdict": "PASS"},
                                         **OK)["verdict"], "REJECTED")
        honest = R.replay_frozen(summary_claim="FAIL", **OK)
        self.assertEqual((honest["verdict"], honest["errors"]), ("FAIL", []))

    def test_missing_permission_rejected(self):
        for perm in (None, {}, {"disposition": "pending"}, "pending", True):
            rep = R.replay_frozen(permission=perm, evidence_complete=True)
            self.assertEqual(rep["verdict"], "REJECTED", perm)
            self.assertIs(rep["qualified"], False)
        for ev in (None, 1, "true", False):
            rep = R.replay_frozen(permission={"disposition": "cleared"},
                                  evidence_complete=ev)
            self.assertEqual(rep["verdict"], "REJECTED", ev)

    def test_synthetic_passing_not_qualified(self):
        # Same +250 shift, but honestly labelled synthetic: screen pass
        # arithmetic only, qualified stays False, kind is SYNTHETIC.
        rep = R.replay_synthetic(copy.deepcopy(LED), hot_shifted(250.0),
                                 dict(DECKS), dict(LOGS), **OK)
        self.assertEqual(rep["verdict"], "SUMMARY_REPLAY_SCREEN_PASS")
        self.assertEqual(rep["evidence_kind"], "SYNTHETIC")
        self.assertIs(rep["qualified"], False)
        self.assertEqual(rep["errors"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
