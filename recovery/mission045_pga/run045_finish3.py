"""Mission045 PGA finish3: RC-LPF rerun with .ic at target + 97.7us tran
(50k tau3.18us / 20k tau7.96us settling biased the 48.8us decks)."""
import json
import numpy as np
import run045 as M
R, T, M45 = M.R, M.T, M.M45
IC = {"dc0": "1.45", "dcp20": "1.29", "dcm20": "1.61"}

def decks3():
    decks = {}
    for pre, cap, corners in (("rclpfb", "31.8p", ("ss105", "ffm40", "tt27")),
                              ("lpf20b", "79.6p", ("ss105", "ffm40"))):
        for c in corners:
            for lab, vin in M.VINS:
                n = f"{pre}_{c}_tran_{lab}"; t = M.base_tran(n, c, vin)
                t = t.replace(".tran", f"Rlpf out lpf 100k\nClpf lpf 0 {cap}\n.tran", 1)
                t = t.replace("v(mid)", "v(mid) v(lpf)")
                t = t.replace(".ic ", f".ic v(lpf)={IC[lab]} ")
                t = t.replace(".tran 1n 48.82812u", ".tran 1n 97.65624u")
                decks[n] = t
    return decks

if __name__ == "__main__":
    d, bad = M.run_decks("pga", decks3())
    out = {"bad": bad}
    for pre, corners in (("rclpfb", ("ss105", "ffm40", "tt27")), ("lpf20b", ("ss105", "ffm40"))):
        for c in corners:
            st = {}
            for lab, _ in M.VINS:
                dd = R.parse_raw(d / "raw" / f"{pre}_{c}_tran_{lab}.raw")
                t, v = dd["time"], dd["v(lpf)"]
                m = t >= 78.125e-6  # last 8 chop periods
                st[lab] = dict(mean_V=round(float(np.mean(v[m])), 6),
                               ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 4),
                               ripple_rms_uV=round(float(np.std(v[m])) * 1e6, 2))
            h = {lab: dict(mean_out_V=st[lab]["mean_V"]) for lab, _ in M.VINS}
            out[f"{pre}_{c}"] = dict(stats=st, gain_off=M.gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
            print(pre, c, out[f"{pre}_{c}"]["gain_off"], st["dcp20"]["ripple_pp_mV"],
                  st["dc0"]["ripple_pp_mV"], flush=True)
    (M45 / "results_finish3.json").write_text(json.dumps(out, indent=1, allow_nan=False))
    comb = json.loads((M45 / "results.json").read_text()); comb["finish3"] = out
    (M45 / "results.json").write_text(json.dumps(comb, indent=1, allow_nan=False))
    print("saved results_finish3.json + re-merged, bad=", bad)
