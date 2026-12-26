#!/usr/bin/env python3
"""Mission093 tran startup MC on adopted bg092_cand.
Mismatch-only (sw_stat_global=0), fresh seeds 301-316 (091/092 used
101-132, 090 global 201-220). Conditions ff-40/ss-40 r50 n=16 each
(worst nominal ramp, 092 nb+31.2mV) + r1 n=8 each exploratory
(cold corners are startup-worst; tt/ss105 tran MC owed, CPU-bound
under parallel missions ~8min/deck wall).
Step 0.5us max (092 used 0.1-0.25; candidate nb peak is a broad
throttled-seed hump at t~39us on r50, not a narrow spike; nominal
ff-40 r50 replication below checks coarse-step nb+ vs 092 +31.2mV).
extra settle 150us (092 settle 53-91us at r1). Solver method=gear + reltol 0.003/trtol 2 (trap decks ~55s CPU/deck
under shared quota vs gear ~7s; gear nb+ on s301 test deck 32.6mV,
looser LTE 35.0mV rejected); nominal replication checks gear bias vs 092 trap.
nb peak referenced to each seed's own tran-final nb."""
import sys, json
sys.path.insert(0, 'scripts')
from common093 import *
import numpy as np

CONDS = [("ff", -40, 50, 16), ("ss", -40, 50, 16),
         ("ff", -40, 1, 8), ("ss", -40, 1, 8)]

def job(spec):
    name, corner, temp, ramp, seed = spec  # seed None = nominal
    extra = 150
    step = 0.5
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + BGINC +
         body(temp, vdd_src=f"PWL(0 0 {ramp}u 3.3 {ramp+extra}u 3.3)", loads=TRAN_LOADS) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran {step}u {ramp+extra}u 0 {step}u uic\n"
         f".control\nrun\nwrdata {csv} v(vdd) v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.st) "
         "v(xbg.stb) v(xbg.pg) v(xbg.nb) v(xbg.nn) v(xbg.vbc) v(xbg.seedm) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vdd, vref, nt1, nt2, st, stb, pg, nb, nn, vbc, seedm, idd = [a[:, i] for i in range(1, 24, 2)]
    fin = lambda x: float(np.median(x[t > t[-1] - 20]))
    vf, nbf = fin(vref), fin(nb)
    over1 = np.where(np.abs(vref - vf) > 0.001)[0]
    settle = float(t[over1[-1]]) if len(over1) else 0.0
    # st episodes above 1.0V (detector re-trigger / chatter count)
    above = st > 1.0
    episodes = int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0))
    return name, dict(corner=corner, temp=temp, ramp_us=ramp, seed=seed,
        started=bool(vf > 1.1), vref_final=vf, nb_final=nbf,
        nb_peak_over_mV=float((nb.max() - nbf) * 1e3), nb_peak_abs=float(nb.max()),
        t_nb_peak_us=float(t[int(np.argmax(nb))]),
        vref_peak_over_mV=float((vref.max() - vf) * 1e3),
        idd_final_uA=float(-fin(idd) * 1e6), idd_peak_uA=float(-idd.min() * 1e6),
        st_final=fin(st), st_episodes=episodes, pg_min=float(pg.min()),
        settle_1mV_us=settle, nt1_final=fin(nt1))

if __name__ == "__main__":
    specs = []
    for corner, temp, ramp, n in CONDS:
        for s in range(301, 301 + n):
            specs.append((f"tr093_{corner}{temp}_r{ramp}_s{s}", corner, temp, ramp, s))
    specs.append(("tr093_nom_ff-40_r50", "ff", -40, 50, None))
    specs.append(("tr093_nom_ss-40_r50", "ss", -40, 50, None))
    # r200 nominal needs step handling: job uses 0.25 step, extra200 -> ok
    res = parallel(specs, job, workers=4)
    summary = {}
    for corner, temp, ramp, n in CONDS:
        rows = [res[f"tr093_{corner}{temp}_r{ramp}_s{s}"] for s in range(301, 301 + n)]
        ok = [r for r in rows if "fail" not in r]
        key = f"{corner}{temp}_r{ramp}"
        summary[key] = dict(
            n=len(rows), n_fail_deck=len(rows) - len(ok),
            n_started=sum(r["started"] for r in ok),
            nb_peak_over_mV=sigma_ci([r["nb_peak_over_mV"] for r in ok]),
            n_nb_over_50=sum(r["nb_peak_over_mV"] > 50 for r in ok),
            worst_seed=max(ok, key=lambda r: r["nb_peak_over_mV"])["seed"] if ok else None,
            vref_final_V=sigma_ci([r["vref_final"] for r in ok]),
            vref_peak_over_mV=sigma_ci([r["vref_peak_over_mV"] for r in ok]),
            settle_1mV_us=sigma_ci([r["settle_1mV_us"] for r in ok]),
            idd_final_uA=sigma_ci([r["idd_final_uA"] for r in ok]),
            idd_peak_uA_max=max(r["idd_peak_uA"] for r in ok) if ok else None,
            st_final_max=max(r["st_final"] for r in ok) if ok else None,
            st_episodes_max=max(r["st_episodes"] for r in ok) if ok else None,
            n_st_episodes_gt1=sum(r["st_episodes"] > 1 for r in ok))
        s = summary[key]
        print(key, f"started {s['n_started']}/{s['n']} nb+ mean {s['nb_peak_over_mV']['mean']:.1f} "
              f"sig {s['nb_peak_over_mV']['sigma']:.1f} CI[{s['nb_peak_over_mV']['sigma_ci95'][0]:.1f},"
              f"{s['nb_peak_over_mV']['sigma_ci95'][1]:.1f}] max {s['nb_peak_over_mV']['max']:.1f} "
              f"over50 {s['n_nb_over_50']} vrefSig {s['vref_final_V']['sigma']*1e3:.2f}mV "
              f"settleMax {s['settle_1mV_us']['max']:.0f}us stEpiMax {s['st_episodes_max']}", flush=True)
    for nm in ("tr093_nom_ff-40_r50", "tr093_nom_ss-40_r50"):
        print(nm, res[nm], flush=True)
    json.dump(dict(per_deck=res, summary=summary), open(M / "results/tran_mc093.json", "w"), indent=1)
    print("TRAN_MC093_DONE", len(res))
