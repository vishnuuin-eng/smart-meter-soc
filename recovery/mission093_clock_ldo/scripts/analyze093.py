#!/usr/bin/env python3
"""Mission093 analysis: clock edge timing/skew + PGA gain/asym (091 method)."""
import json, math, pathlib, re
import numpy as np
M = pathlib.Path(__file__).parent.parent

def parse_raw(path):
    lines = path.read_text(errors="ignore").splitlines(); vars_ = []; i = 0
    while i < len(lines):
        if lines[i].startswith("Variables:"):
            i += 1
            while i < len(lines) and not lines[i].startswith("Values:"):
                p = lines[i].split()
                if len(p) >= 2: vars_.append(p[1])
                i += 1
            break
        i += 1
    vals = []; row = []
    for ln in lines[i+1:]:
        p = ln.split()
        if not p: continue
        try: nums = [float(x) for x in p]
        except Exception: continue
        row = nums[1:] if len(row) == 0 and len(nums) >= 2 else row + nums
        if len(row) >= len(vars_): vals.append(row[:len(vars_)]); row = []
    a = np.array(vals); return {v: a[:, j] for j, v in enumerate(vars_)}

def crossings(t, v, thr, t0, t1):
    out = []
    for i in range(1, len(t)):
        if t[i] < t0 or t[i] > t1: continue
        if (v[i-1]-thr)*(v[i]-thr) < 0:
            frac = (thr-v[i-1])/(v[i]-v[i-1])
            out.append((float(t[i-1]+frac*(t[i]-t[i-1])),
                        'up' if v[i] > v[i-1] else 'dn'))
    return out

def clk_stats(name, vdd):
    dd = parse_raw(M / f"raw/{name}.raw"); t = dd["time"]
    # settled window anchored on a cmdA falling edge ~1 period before end
    P = 2.441406e-6; t_end = t.max()
    dns = [tt for tt, d in crossings(t, dd["v(cmda)"], vdd/2, t_end-1.6*P, t_end-0.4*P)
           if d == 'dn']
    t_ref = dns[0] if dns else t_end - P
    t0 = t_ref - 100e-9; t_end = t_ref + P - 100e-9
    nodes = {"m": vdd/2, "cmdA": vdd/2, "cmdA_b": vdd/2, "cmdB": vdd/2,
             "cmdB_b": vdd/2, "divA": vdd/2, "divA_b": vdd/2, "divB": vdd/2,
             "divB_b": vdd/2, "chbr": 0.8, "chbr_b": 0.8}
    edges = {}
    for n, thr in nodes.items():
        if f"v({n.lower()})" in dd:
            edges[n] = [(round((tt-t0)*1e9, 2), d) for tt, d in
                        crossings(t, dd[f"v({n.lower()})"], thr, t0, t_end)]
    # reference: cmdA falling edge in window (first dn)
    ref = round((t_ref-t0)*1e9, 2)
    rel = {}
    if ref is not None:
        for n, es in edges.items():
            rel[n] = [(round(tt-ref, 2), d) for tt, d in es]
    mset = t >= t0
    # edge slew 10-90% for cmdA fall / cmdB rise / chbr fall (first in window)
    def slew(node, direction, hi):
        v = dd[f"v({node.lower()})"]
        es = crossings(t, v, hi/2, t0, t_end)
        e = next((tt for tt, d in es if d == direction), None)
        if e is None: return None
        lo, hi_t = (0.1*hi, 0.9*hi) if direction == 'up' else (0.9*hi, 0.1*hi)
        def tc(thr):
            c = crossings(t, v, thr, e-100e-9, e+100e-9)
            c = [tt for tt, d in c if d == direction]
            return c[0] if c else None
        a, b = tc(lo), tc(hi_t)
        return round(abs(b-a)*1e9, 2) if a and b else None
    # non-overlap: cmdA dn -> cmdB up ; overlap return: cmdA up -> cmdB dn
    def first(node, direction, after=-1e9):
        return next((tt for tt, d in rel.get(node, []) if d == direction and tt > after), None)
    cmdB_up = first("cmdB", 'up'); divA_dn = first("divA", 'dn')
    chbr_dn = first("chbr", 'dn'); chbrb_up = first("chbr_b", 'up')
    divB_up = first("divB", 'up')
    cmdA_up = first("cmdA", 'up', 100); cmdB_dn = first("cmdB", 'dn', 100)
    chbr_up = first("chbr", 'up', 100); divA_up = first("divA", 'up', 100)
    res = dict(edges_rel_cmdAfall_ns=rel,
               divA_delay_ns=divA_dn, cmdB_guard_ns=cmdB_up,
               divB_delay_ns=divB_up, chbr_lag_ns=chbr_dn, chbrb_lag_ns=chbrb_up,
               cmdA_pw_low_ns=cmdA_up,
               return_divA_ns=(divA_up-cmdA_up) if divA_up and cmdA_up else None,
               return_cmdB_dn_rel_cmdAup_ns=(cmdB_dn-cmdA_up) if cmdB_dn and cmdA_up else None,
               return_chbr_lag_ns=(chbr_up-cmdA_up) if chbr_up and cmdA_up else None,
               slew_cmdA_fall_ns=slew("cmdA", 'dn', vdd),
               slew_cmdB_rise_ns=slew("cmdB", 'up', vdd),
               slew_chbr_fall_ns=slew("chbr", 'dn', 1.6),
               idd_uA_settled=round(float(-np.mean(dd["i(vdd)"][mset])*1e6), 2),
               chn_range_V=[round(float(dd["v(chn)"][mset].min()), 3),
                            round(float(dd["v(chn)"][mset].max()), 3)] if "v(chn)" in dd else None,
               pb_V=round(float(np.mean(dd["v(xclk.pb)"][mset])), 3) if "v(xclk.pb)" in dd else None,
               nb_V=round(float(np.mean(dd["v(xclk.nb)"][mset])), 3) if "v(xclk.nb)" in dd else None)
    return res

def tran_stats(name):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    m = t >= 19.53125e-6
    mean = float(np.mean(vv[m]))
    tu0 = np.linspace(19.53125e-6, 24.4140625e-6, 8192, endpoint=False)
    vu0 = np.interp(tu0, t, vv)
    per = 4096
    bc = np.convolve(np.concatenate([vu0, vu0]), np.ones(per)/per, mode="valid")[:len(vu0)]
    clocks = np.vstack([dd[k] for k in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)")])
    terms = np.vstack([dd[k] for k in ("v(inp)", "v(inn)", "v(xpga.g1)",
                                       "v(xpga.g2)", "v(xbuf.g1)", "v(xbuf.g2)")])
    hi = clocks[:, m].max(axis=0); lo = clocks[:, m].min(axis=0)
    oxide = float(max(np.max(hi-terms[:, m].min(axis=0)),
                      np.max(terms[:, m].max(axis=0)-lo)))
    return dict(mean=mean, ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
                idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3),
                boxcar_resid_mVpp=round(float((bc.max()-bc.min())*1e3), 4),
                oxide_bound_settled_V=round(oxide, 3),
                clock_range_settled_V=[round(float(clocks[:, m].min()), 3),
                                       round(float(clocks[:, m].max()), 3)])

def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_avg=round((gp+gm)/2, 4),
                gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
                asym_pct=round(abs(gp-gm)/8*100, 3),
                offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
                ripple_pp_mV=round(st[20]["ripple_mV"], 2),
                ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
                boxcar_resid_mVpp=st[20]["boxcar_resid_mVpp"],
                idd_mA=round(st[0]["idd_mA"], 4),
                oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st))

def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")
def group(prefix):
    if all((M / f"raw/{prefix}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
        return gain_metrics({dv: tran_stats(f"{prefix}_{dvtag(dv)}")
                             for dv in (-20, 0, 20)})
    return None

if __name__ == "__main__":
    out = {}
    CORN_VDD = {"ss105": 3.0, "ssm40": 3.0, "tt27": 3.3, "ffm40": 3.6,
                "ff105": 3.6, "tt105": 3.3}
    clk = {}
    for f in sorted((M / "raw").glob("clksa*.raw")):
        name = f.stem; corn = name.split("_")[1]
        try: clk[name] = clk_stats(name, CORN_VDD[corn])
        except Exception as e: clk[name] = {"error": str(e)}
    out["clksa"] = clk
    mc = {}
    for f in sorted((M / "raw").glob("clkmc_*.raw")):
        name = f.stem; corn = name.split("_")[1]
        try: mc[name] = clk_stats(name, CORN_VDD[corn])
        except Exception as e: mc[name] = {"error": str(e)}
    if mc:
        out["clkmc"] = mc
        for corn in ("tt27", "ssm40"):
            rows = [v for k, v in mc.items() if k.startswith(f"clkmc_{corn}")]
            summ = {}
            for key in ("divA_delay_ns", "cmdB_guard_ns", "chbr_lag_ns",
                        "return_chbr_lag_ns", "idd_uA_settled"):
                vals = [r[key] for r in rows if r.get(key) is not None]
                if vals:
                    summ[key] = dict(mean=round(float(np.mean(vals)), 2),
                                     sd=round(float(np.std(vals, ddof=1)), 2) if len(vals) > 1 else None,
                                     min=round(float(np.min(vals)), 2),
                                     max=round(float(np.max(vals)), 2), n=len(vals))
            out[f"clkmc_{corn}_summary"] = summ
    for prefix in ["pga_symideal", "pga_clkopen", "pga_clkcal", "pga_clk2open", "pga_clk2cal", "pga_clk2i12p5", "pga_clk2i12p5rf16186"]:
        cc = {}
        for corn in ("ss105", "ssm40", "tt27", "ffm40"):
            g = group(f"{prefix}_{corn}")
            if g: cc[corn] = g
        if cc: out[prefix] = cc
    sym2 = {}
    for vname in ("g42l79", "g51l79", "g51l68", "g60l79", "g60l85", "g68l90", "g60l90", "g60l79d1176", "g68l90d1176", "g60l79d1164"):
        for corn in ("ssm40", "tt27", "ss105", "ffm40"):
            g = group(f"pga_sym{vname}_{corn}")
            if g: sym2[f"{vname}_{corn}"] = g
    if sym2: out["sym2"] = sym2
    skew = {}
    for corn in ("tt27", "ss105", "ffm40"):
        for sh in (-40, -25, -15, -6, 6, 15, 25, 40):
            tag = f"pga_skew{sh:+d}_{corn}".replace("+", "p").replace("-", "m")
            g = group(tag)
            if g: skew[f"{corn}_chbr{sh:+d}ns"] = g
    if sym2:
        for k, v in sym2.items(): print(k, v["gain_err_pct"], v["asym_pct"], v["ripple_pp_mV"])
    if skew: out["skew_sweep"] = skew
    json.dump(out, open(M / "results/results093_clock.json", "w"), indent=1)
    for name, r in clk.items():
        print(name, {k: r.get(k) for k in ("divA_delay_ns", "cmdB_guard_ns",
              "chbr_lag_ns", "return_chbr_lag_ns", "idd_uA_settled")})
    for k in ("pga_symideal", "pga_clkopen", "pga_clkcal", "pga_clk2open", "pga_clk2cal", "pga_clk2i12p5", "pga_clk2i12p5rf16186"):
        if k in out: print(k, json.dumps(out[k]))
    if sym2:
        for k, v in sym2.items(): print(k, v["gain_err_pct"], v["asym_pct"], v["ripple_pp_mV"])
    if skew:
        for k, v in skew.items():
            print(k, v["gain_err_pct"], v["asym_pct"])
