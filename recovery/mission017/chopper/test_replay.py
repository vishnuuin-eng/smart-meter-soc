#!/usr/bin/env python3
"""Positive replay + negative controls. Run: python3 -m pytest test_replay.py
(or plain python3 test_replay.py). Negative controls must be REJECTED."""
import copy
from replay_verify import verify, load_src

LED, RES, DECKS, LOGS = load_src()


def errs(led=LED, res=RES, decks=DECKS, logs=LOGS, claim=None):
    return verify(copy.deepcopy(led), copy.deepcopy(res),
                  dict(decks), dict(logs), summary_claim=claim)[0]


def test_positive_replay_clean_and_fail():
    e, rep = verify(copy.deepcopy(LED), copy.deepcopy(RES), dict(DECKS), dict(LOGS))
    assert e == [], e
    assert rep["verdict_recomputed"] == "FAIL"
    assert rep["per_corner"]["ff125"]["absmean_plus_3sigma_uv"] == 714.79
    assert rep["per_corner"]["ff125"]["max_abs_uv"] == 572.86
    assert abs(rep["per_corner"]["ffm40"]["absmean_plus_3sigma_uv"] - 481.93) <= 0.02  # pair-avg vs rounded-D rounding
    assert rep["per_corner"]["ffm40"]["max_abs_uv"] == 330.96
    assert rep["exceeding_seeds_ff125"] == [105, 109]
    assert rep["nominal_core1125_ff125_uv"] == -372.42
    assert rep["subset_seeds101_105"]["ffm40"]["absmean_plus_3sigma_uv"] == 570.40


def test_missing_seed_rejected():
    res = [r for r in RES if r["name"] != "pair_core125_s109_ff125"]
    led = [e for e in LED if e["name"] != "pair_core125_s109_ff125"]
    assert errs(led, res)


def test_duplicate_rejected():
    res = copy.deepcopy(RES); res[1] = copy.deepcopy(res[0])
    assert errs(res=res)


def test_changed_unit_rejected():
    res = copy.deepcopy(RES)
    for r in res:  # uV -> mV relabel/scale: schema must refuse
        r["pair_avg_mV"] = [x / 1000 for x in r.pop("pair_avg_uv")]
        r["D_pair_mean_mV"] = r.pop("D_pair_mean_uv") / 1000
    assert errs(res=res)
    res2 = copy.deepcopy(RES)  # values silently scaled x1000 under uV label
    for r in res2:
        r["pair_avg_uv"] = [x * 1000 for x in r["pair_avg_uv"]]
        r["D_pair_mean_uv"] *= 1000
    assert errs(res=res2)


def test_mismatched_deck_rejected():
    decks = dict(DECKS)
    decks["pair_core125_s105_ff125"] = DECKS["pair_core125_s105_ffm40"]  # wrong corner deck
    assert errs(decks=decks)
    decks2 = dict(DECKS)
    decks2["pair_core125_s105_ff125"] = DECKS["pair_core125_s105_ff125"].replace(
        ".options seed=105", ".options seed=106")
    assert errs(decks=decks2)


def test_fabricated_passing_summary_rejected():
    assert errs(claim="PASS")          # recomputed verdict is FAIL
    assert errs(claim="FAIL") == []    # honest claim accepted
    res = copy.deepcopy(RES)           # flipped producer pass flags also caught
    for r in res:
        r["gate500_pass"] = True
    assert errs(res=res)


def test_tampered_D_rejected():
    res = copy.deepcopy(RES)
    res[4]["D_pair_mean_uv"] = -400.0  # seed105 ff125 made to pass on paper
    assert errs(res=res)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print("PASS", fn.__name__)
    print(f"{len(fns)}/{len(fns)} tests passed")
