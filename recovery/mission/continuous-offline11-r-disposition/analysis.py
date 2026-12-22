#!/usr/bin/env python3
"""Offline11: mechanism + disposition analysis for R Phase A' F6 FAIL.

Offline only: reads existing results.json / raw files, 0 simulator runs.
Writes results.json next to this file.
"""
import bisect
import json
import pathlib
import statistics as st

HERE = pathlib.Path(__file__).resolve().parent
MISSION = HERE.parent
AP = json.load(open(MISSION / "continuous-r-phase-a-prime-exec/results.json"))
BV = json.load(open(MISSION / "continuous-b-v2-exec/results.json"))
TR = json.load(open(MISSION / "continuous-b-triple-exec/results.json"))["phase1_sc"]
ROWS = ["C05_tt", "C05_cold", "candB_tt", "F5_hot"]


def points(row):
    """e_long (uV) at Vinj = -1,-0.5,0,+0.5,+1 mV, per step j=0..7."""
    return {
        -1.0: BV["phaseA_decks"][f"inj_{row}_im1"]["e_long_uv"],
        -0.5: AP["rows"][row]["e_minus_uv"],
        0.0: AP["rows"][row]["e_base_uv"],
        0.5: AP["rows"][row]["e_plus_uv"],
        1.0: BV["phaseA_decks"][f"inj_{row}_ip1"]["e_long_uv"],
    }


def midpoint(e, d):
    return [(e[d][j] + e[-d][j]) / 2 - e[0.0][j] for j in range(8)]


def interval_slopes(e, j):
    vs = [-1.0, -0.5, 0.0, 0.5, 1.0]
    return [(e[b][j] - e[a][j]) / (b - a) for a, b in zip(vs, vs[1:])]


def line_from_base_plus(e, j):
    """Line through base point with slope from the +0.5..+1 interval.
    Returns (a, b) e = a + b*v (v in mV, e in uV)."""
    b = (e[1.0][j] - e[0.5][j]) / 0.5
    return e[0.0][j], b


def shift(e, j, v):
    """Observed e(v) minus base+plus line prediction at v."""
    a, b = line_from_base_plus(e, j)
    return e[v][j] - (a + b * v)


def parse_raw(path):
    lines = open(path).read().splitlines()
    i = lines.index("Values:") + 1
    vals = []
    for ln in lines[i:]:
        s = ln.split()
        if not s:
            continue
        if len(s) == 2:
            vals.append([float(s[1])])
        else:
            vals[-1].append(float(s[0]))
    return vals


def interp(vals, t, col):
    ts = [v[0] for v in vals]
    k = bisect.bisect_left(ts, t)
    if k == 0:
        return vals[0][col]
    t0, t1 = ts[k - 1], ts[k]
    y0, y1 = vals[k - 1][col], vals[k][col]
    return y0 + (y1 - y0) * (t - t0) / (t1 - t0)


def level_midpoint_dev(row, d):
    """((out(+d)+out(-d))/2 - out_base) in uV at out_long indices 0..11."""
    if d == 0.5:
        dp = AP["decks"][f"ap_inj_{row}_ip05"]["out_long_v"]
        dm = AP["decks"][f"ap_inj_{row}_im05"]["out_long_v"]
    else:
        dp = BV["phaseA_decks"][f"inj_{row}_ip1"]["out_long_v"]
        dm = BV["phaseA_decks"][f"inj_{row}_im1"]["out_long_v"]
    base = TR[f"{row}_a10"]["out_long_v"]
    return [((dp[i] + dm[i]) / 2 - base[i]) * 1e6 for i in range(12)]


def rising_steps(out_long):
    """Rising (L->H) step sizes in mV at even out indices k=2,4,6,8,10."""
    return {k: (out_long[k] - out_long[k - 1]) * 1e3 for k in (2, 4, 6, 8, 10)}


def main():
    out = {"offline_only": True, "simulator_runs": 0, "rows": {}}
    for row in ROWS:
        e = points(row)
        m05, m1 = midpoint(e, 0.5), midpoint(e, 1.0)
        r = {
            "e_uv_by_vinj_mv": {str(v): e[v] for v in sorted(e)},
            "midpoint_d05_uv": m05,
            "midpoint_d1_uv": m1,
            "interval_slopes_uv_per_mv": [interval_slopes(e, j) for j in range(8)],
            "shift_minus05_vs_base_plus_line_uv": [shift(e, j, -0.5) for j in range(8)],
            "shift_minus1_vs_base_plus_line_uv": [shift(e, j, -1.0) for j in range(8)],
            "plus05_resid_vs_base_plus_line_uv": [shift(e, j, 0.5) for j in range(8)],
            "level_midpoint_dev_d05_uv": level_midpoint_dev(row, 0.5),
            "level_midpoint_dev_d1_uv": level_midpoint_dev(row, 1.0),
            "E_comb_uv": AP["rows"][row]["E_comb"]["value_uv"],
            "E_comb_verdict": AP["rows"][row]["E_comb"]["verdict"],
            "Q_archived_direct_uv": AP["rows"][row]["Q_archived_direct_uv"],
            "Q_nominal_legacy_uv": AP["rows"][row]["Q_nominal_legacy_uv"],
            "legacy_dxmax_sample_base_uv": AP["rows"][row]["legacy_dxmax_sample_base_uv"],
        }
        # m(d) = c*d^2 - delta decomposition per parity (2 points, exact fit,
        # descriptive only -- not validation)
        r["midpoint_decomp"] = {}
        for parity, name in ((0, "even"), (1, "odd")):
            js = list(range(parity, 8, 2))
            a05, a1 = st.mean(m05[j] for j in js), st.mean(m1[j] for j in js)
            c = (a1 - a05) / 0.75
            r["midpoint_decomp"][name] = {
                "m_d05_mean_uv": a05, "m_d1_mean_uv": a1,
                "c_uv_per_mv2": c, "delta_uv": c - a1,
            }
        out["rows"][row] = r

    # F5_hot raw-waveform onset: rising-step sizes per deck (existing raws)
    decks = {
        "base": TR["F5_hot_a10"]["out_long_v"],
        "plus05": AP["decks"]["ap_inj_F5_hot_ip05"]["out_long_v"],
        "minus05": AP["decks"]["ap_inj_F5_hot_im05"]["out_long_v"],
        "plus1": BV["phaseA_decks"]["inj_F5_hot_ip1"]["out_long_v"],
        "minus1": BV["phaseA_decks"]["inj_F5_hot_im1"]["out_long_v"],
    }
    out["f5_hot_rising_step_mv"] = {k: rising_steps(v) for k, v in decks.items()}
    out["f5_hot_H_level_v"] = {
        k: {i: v[i] for i in (0, 2, 4, 6, 8, 10)} for k, v in decks.items()
    }
    # midpoint deviation vs time inside phi2, from existing raw files
    base_raw = parse_raw(MISSION / "continuous-b-triple-exec/decks/p1_sc_F5_hot_a10.raw")
    raw = {}
    for label, pp, pm in (
        ("d05", "continuous-r-phase-a-prime-exec/decks/ap_inj_F5_hot_ip05.raw",
         "continuous-r-phase-a-prime-exec/decks/ap_inj_F5_hot_im05.raw"),
        ("d1", "continuous-b-v2-exec/decks/a_inj_F5_hot_ip1.raw",
         "continuous-b-v2-exec/decks/a_inj_F5_hot_im1.raw"),
    ):
        vp, vm = parse_raw(MISSION / pp), parse_raw(MISSION / pm)
        dev = {}
        for k in range(12):
            t = k * 3286e-9 + 3110e-9  # phi2+2500ns (e_long time)
            dev[k] = ((interp(vp, t, 1) + interp(vm, t, 1)) / 2
                      - interp(base_raw, t, 1)) * 1e6
        raw[label] = dev
    out["f5_hot_raw_level_midpoint_dev_uv"] = raw

    # Diagnostic predictions under threshold-shift model (line = base+plus)
    e = points("F5_hot")
    pred = {}
    for v in (-0.4, -0.25, -0.1, 0.0, 0.1):
        pred[str(v)] = []
        for j in range(8):
            a, b = line_from_base_plus(e, j)
            pred[str(v)].append({"unshifted_uv": a + b * v,
                                 "shifted_even_uv": a + b * v + (124.6 if j % 2 == 0 else 0.0)})
    out["diagnostic_predictions_f5_hot"] = pred
    # threshold crossing Vinj estimate per even step index k=j+4 (H level)
    # H*(threshold) bracket: minus05 H at k=2 unshifted, k=4 shifted
    h_star = (decks["minus05"][2] + decks["minus05"][4]) / 2
    out["threshold_H_bracket_v"] = {
        "minus05_H_k2_unshifted": decks["minus05"][2],
        "minus05_H_k4_shifted": decks["minus05"][4],
        "midpoint_estimate": h_star,
    }
    vstar = {}
    for k in (4, 6, 8, 10):
        sens = (decks["plus05"][k] - decks["base"][k]) / 0.5  # V per mV
        vstar[k] = (h_star - decks["base"][k]) / sens
    out["threshold_vstar_mv_by_H_index"] = vstar

    out["retained"] = {
        "F6": "FAIL retained; F5_hot m_max d0.5=63.065uV vs predicted 15.655 accept 7.827-31.310",
        "spent_expired": "8/12 spent, 4 expired, no carry-over",
        "phaseB147": "HOLD unchanged",
        "limits": "Q/D 500/500 uV, extraction budget 50 uV, unchanged",
        "other_fails": "B v2 Phase A 27/177, fnoicor=1, 20mV, tt sigma 0.720>0.70 retained",
    }
    out["options"] = [
        {"id": "A_stop_R", "cap_evals": 0, "phaseB147": "dead/HOLD"},
        {"id": "B_diagnostic_cap8", "cap_evals": 8, "phaseB147": "HOLD, fresh decision after"},
        {"id": "C_c05_only_A2prime_cap6", "cap_evals": 6, "phaseB147": "fresh decision after A'' PASS"},
        {"id": "D_legacy_metric_det_only", "cap_evals": 0, "phaseB147": "not qualified"},
        {"id": "E_null_primary", "cap_evals": 279, "phaseB147": "included, rejected on cost"},
    ]
    out["recommendation"] = "B diagnostic cap8 first; if no spend, A stop R over C/D waiver paths"
    with open(HERE / "results.json", "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", HERE / "results.json")
    fh = out["rows"]["F5_hot"]
    print("F5_hot shift-0.5 even uV:", [round(fh["shift_minus05_vs_base_plus_line_uv"][j], 2) for j in (0, 2, 4, 6)])
    print("F5_hot shift-1   even uV:", [round(fh["shift_minus1_vs_base_plus_line_uv"][j], 2) for j in (0, 2, 4, 6)])
    print("F5_hot plus05 resid even:", [round(fh["plus05_resid_vs_base_plus_line_uv"][j], 3) for j in (0, 2, 4, 6)])
    print("level dev d0.5 uV:", [round(x, 1) for x in fh["level_midpoint_dev_d05_uv"]])
    print("level dev d1   uV:", [round(x, 1) for x in fh["level_midpoint_dev_d1_uv"]])
    print("vstar mV:", {k: round(v, 3) for k, v in vstar.items()})


if __name__ == "__main__":
    main()
