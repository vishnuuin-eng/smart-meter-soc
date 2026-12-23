#!/usr/bin/env python3
"""Mission018 replay tests. Run: python3 test_replay018.py
(or python3 -m pytest test_replay018.py). Negative controls must NOT pass.
Offline only; no simulations."""
import copy

from replay018 import replay, load_frozen, provenance, LEVEL

LED, RES, DECKS, LOGS = load_frozen()
OK = dict(permission={"disposition": "cleared"}, evidence_complete=True)


def run(led=LED, res=RES, decks=DECKS, logs=LOGS, claim=None, **kw):
    args = dict(OK)
    args.update(kw)
    return replay(copy.deepcopy(led), copy.deepcopy(res), dict(decks),
                  dict(logs), summary_claim=claim, **args)


def test_positive_replay_is_summary_level_and_fail():
    rep = run()
    assert rep["errors"] == [], rep["errors"]
    assert rep["level"] == LEVEL == "SUMMARY_REPLAY"
    assert rep["records"] == 23
    assert rep["verdict"] == "FAIL" and rep["qualified"] is False
    assert rep["per_corner"]["ff125"]["absmean_plus_3sigma_uv"] == 714.79
    assert rep["per_corner"]["ff125"]["max_abs_uv"] == 572.86
    assert abs(rep["per_corner"]["ffm40"]["absmean_plus_3sigma_uv"]
               - 481.93) <= 0.02
    assert rep["per_corner"]["ffm40"]["max_abs_uv"] == 330.96
    assert rep["exceeding_seeds_ff125"] == [105, 109]
    assert rep["subset_seeds101_105"]["ffm40"][
        "absmean_plus_3sigma_uv"] == 570.40
    assert rep["context_frozen"]["afe_optionC_shortfall_um2"] == 8217


def test_provenance_paths_and_hashes_recorded():
    p = provenance()
    assert p["mission017_module_reused_unmodified"]["hash_matches_frozen"]
    assert p["mission017_module_reused_unmodified"]["path"].endswith(
        "mission017/chopper/replay_verify.py")
    assert len(p["replay018_module"]["sha256"]) == 64
    assert len(p["inputs"]["ledger"]["sha256"]) == 64
    assert p["inputs"]["n_raw_waveforms"] == 0
    assert p["sims_spent_mission018_replay"] == 0


def test_optimistic_fabricated_summary_cannot_pass():
    assert run(claim="PASS")["verdict"] == "REJECTED"
    optimistic = {"verdict": "PASS",
                  "per_corner": {"ff125": {"absmean_plus_3sigma_uv": 480.0,
                                           "max_abs_uv": 490.0}}}
    rep = run(claim=optimistic)
    assert rep["verdict"] == "REJECTED" and rep["errors"]
    # Even a verdict-only optimistic dict with honest numbers is rejected.
    assert run(claim={"verdict": "PASS"})["verdict"] == "REJECTED"
    assert run(claim="FAIL")["errors"] == []          # honest claim ok
    res = copy.deepcopy(RES)                          # flipped flags caught
    for r in res:
        r["gate500_pass"] = True
    assert run(res=res)["verdict"] == "REJECTED"


def test_omitted_seed_cannot_pass():
    for name in ("pair_core125_s109_ff125", "pair_core125_s105_ffm40"):
        res = [r for r in RES if r["name"] != name]
        led = [e for e in LED if e["name"] != name]
        rep = run(led, res)
        assert rep["verdict"] == "REJECTED" and rep["errors"], name


def test_changed_unit_cannot_pass():
    res = copy.deepcopy(RES)                          # uV -> mV relabel
    for r in res:
        r["pair_avg_mV"] = [x / 1000 for x in r.pop("pair_avg_uv")]
        r["D_pair_mean_mV"] = r.pop("D_pair_mean_uv") / 1000
    assert run(res=res)["verdict"] == "REJECTED"
    res2 = copy.deepcopy(RES)                         # x1000 under uV label
    for r in res2:
        r["pair_avg_uv"] = [x * 1000 for x in r["pair_avg_uv"]]
        r["D_pair_mean_uv"] *= 1000
    assert run(res=res2)["verdict"] == "REJECTED"


def test_mismatched_deck_cannot_pass():
    decks = dict(DECKS)                               # wrong-corner deck
    decks["pair_core125_s105_ff125"] = DECKS["pair_core125_s105_ffm40"]
    assert run(decks=decks)["verdict"] == "REJECTED"
    decks2 = dict(DECKS)                              # wrong deck seed
    decks2["pair_core125_s105_ff125"] = DECKS[
        "pair_core125_s105_ff125"].replace(".options seed=105",
                                           ".options seed=106")
    assert run(decks=decks2)["verdict"] == "REJECTED"
    decks3 = dict(DECKS)
    del decks3["pair_core125_s109_ff125"]             # missing deck
    assert run(decks=decks3)["verdict"] == "REJECTED"


def test_missing_permission_cannot_pass():
    for perm in (None, {}, {"disposition": "pending"},
                 {"disposition": "blocked"}, "pending", True, 1):
        rep = run(permission=perm)
        assert rep["verdict"] == "REJECTED" and not rep["qualified"], perm
    # Missing/non-literal evidence completeness likewise cannot pass.
    for ev in (None, 1, "true", False):
        assert run(evidence_complete=ev)["verdict"] == "REJECTED", ev


def test_tampered_pair_average_cannot_pass():
    res = copy.deepcopy(RES)
    for r in res:                                     # shrink exceeders
        if r["name"] in ("pair_core125_s105_ff125",
                         "pair_core125_s109_ff125"):
            r["pair_avg_uv"] = [x / 2 for x in r["pair_avg_uv"]]
            # producer D left stale: D != mean(pair_avg) must be caught
    assert run(res=res)["verdict"] == "REJECTED"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print(f"{len(fns)}/{len(fns)} tests passed")
