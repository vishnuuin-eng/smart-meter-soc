#!/usr/bin/env python3
"""Mission099 anchor reproduction before MC (skill rule: reproduce one
anchor row with exact template, stop if it disagrees).
Anchors from Mission094 REPORT: wide2 standk4.8 tt27 centre off
-3.36mV Idd121.0uA, range +81.0/-71.0 LSB0.596; ff-40 nb+31.2mV trap
nominal (gear 093 nominal 31.6); standk3.7 spot nominal nb+29.9.
Also: nominal centre corners standk3.7, per-corner trim gains
gc27/gp85 (for MC solve), ff-40 saturation margins (collapse check:
spc2 + worst devices, VDD 3.0/3.3/3.6), ss-40 tran st episodes."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

DEV = "mp1 mc1 mc9 mnb1 stail sin1 sfd1 snc1 snc2 outd spref spout spc1 spc2 sup sdet".split()

def op_job(spec):
    name, corner, temp, cc, pc, mis, glob, seed = spec[:8]
    kw = spec[8] if len(spec) > 8 else {}
    pr = " ".join(f"@m.xbg.x{d}.m0[{k}]" for d in DEV for k in ("id", "vgs", "vds", "vth", "vdsat")) \
        if kw.get("dev") else ""
    d = (hdr(LIB[corner], temp, mismatch=mis, glob=glob, seed=seed) + INC +
         body(temp, const_code=cc, ptat_code=pc,
              ptat_params=kw.get("ptat", PTAT_PARAMS),
              core=kw.get("core", "bg092_cand"),
              core_params=kw.get("core_params", ""),
              vdd_src=kw.get("vdd", "3.3")) + NODESET +
         f".control\nop\nprint v(vref) i(vdd) v(xbg.pg) v(xbg.nb) v(xbg.st) v(xbg.nt1) v(xbg.nt2)\n"
         + (f"print {pr}\n" if pr else "") + ".endc\n.end\n")
    out = run_deck(name, d)
    vals = parse_prints(out)
    dev = {}
    for dv in DEV:
        g = lambda k, dv=dv: vals.get(f"@m.xbg.x{dv}.m0[{k}]")
        if g("id") is not None:
            dev[dv] = dict(id_uA=g("id") * 1e6,
                           vov_mV=(abs(g("vgs")) - abs(g("vth"))) * 1e3,
                           sat_margin_mV=(abs(g("vds")) - abs(g("vdsat"))) * 1e3)
    return name, dict(vref=vals.get("v(vref)"),
                      idd_uA=-vals["i(vdd)"] * 1e6 if "i(vdd)" in vals else None,
                      pg=vals.get("v(xbg.pg)"), nb=vals.get("v(xbg.nb)"),
                      st=vals.get("v(xbg.st)"), nt1=vals.get("v(xbg.nt1)"),
                      nt2=vals.get("v(xbg.nt2)"), dev=dev)

def tran_job(spec):
    name, corner, temp, ramp, seed, core, core_params = spec
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC +
         body(temp, vdd_src=f"PWL(0 0 {ramp}u 3.3 {ramp+250}u 3.3)", loads=TRAN_LOADS,
              core=core, core_params=core_params) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.5u {ramp+250}u 0 0.5u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xbg.nb) v(xbg.st) v(xbg.stb) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=1200)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, nb, st, stb, idd = [a[:, 1 + 2 * i] for i in range(5)]
    late = t > t[-1] - 50
    vf = float(np.median(vref[late])); nbf = float(np.median(nb[late]))
    over = np.where(np.abs(vref - vf) > 0.001)[0]
    above = st > 1.0
    episodes = int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0))
    # vref at detector release: last time st crosses 1.0 downward
    rel = np.where(above[:-1] & ~above[1:])[0]
    return name, dict(corner=corner, temp=temp, ramp_us=ramp, seed=seed, core=core,
        core_params=core_params, started=bool(vf > 1.1), vref_final=vf,
        vref_pp_mV=float((vref[late].max() - vref[late].min()) * 1e3),
        vref_peak_over_mV=float((vref.max() - vf) * 1e3),
        nb_peak_over_mV=float((nb.max() - nbf) * 1e3),
        settle_1mV_us=float(t[over[-1]]) if len(over) else 0.0,
        st_episodes=episodes, st_final=float(np.median(st[late])),
        vref_at_release=float(vref[rel[-1]]) if len(rel) else None,
        idd_final_uA=float(-np.median(idd[late]) * 1e6),
        idd_peak_uA=float(-idd.min() * 1e6))

if __name__ == "__main__":
    jobs = []
    # 094 anchor: standk4.8 tt27 centre/endpoints
    for cc in (0, 128, 255):
        jobs.append((f"anc099_sk48_tt27_c{cc}", "tt", 27, cc, 32, 0, 0, None,
                     dict(ptat="standk=4.8")))
    # standk3.7 nominal centre corners x temps + endpoints tt27/ff-40/ss105
    for corner in ("tt", "ss", "ff"):
        for temp in TEMPS_MC:
            jobs.append((f"anc099_nom_{corner}{temp}", corner, temp, 128, 32, 0, 0, None))
    for corner, temp in (("tt", 27), ("ff", -40), ("ss", 105)):
        for cc in (0, 255):
            jobs.append((f"anc099_rng_{corner}{temp}_c{cc}", corner, temp, cc, 32, 0, 0, None))
    # gains per corner: gc27 (cc144), gp85 (pc48 vs centre85)
    for corner in ("tt", "ss", "ff"):
        jobs.append((f"anc099_gain_{corner}_gc27", corner, 27, 144, 32, 0, 0, None))
        jobs.append((f"anc099_gain_{corner}_gp85", corner, 85, 128, 48, 0, 0, None))
    # ff-40 / ss-40 collapse margins x VDD
    for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27)):
        for vdd in ("3.0", "3.3", "3.6"):
            jobs.append((f"anc099_marg_{corner}{temp}_v{vdd}", corner, temp, 128, 32,
                         0, 0, None, dict(dev=True, vdd=vdd)))
    r = parallel(jobs, op_job, workers=4)
    a = r["anc099_sk48_tt27_c128"]
    print(f"ANCHOR sk4.8 tt27 off{(a['vref']-1.216)*1e3:+.2f}mV (094 -3.36) "
          f"Idd{a['idd_uA']:.1f}uA (094 121.0) range "
          f"+{(r['anc099_sk48_tt27_c0']['vref']-a['vref'])*1e3:.1f}/"
          f"-{(a['vref']-r['anc099_sk48_tt27_c255']['vref'])*1e3:.1f}mV (094 +81/-71)", flush=True)
    gains = {}
    for corner in ("tt", "ss", "ff"):
        gc = (r[f"anc099_gain_{corner}_gc27"]["vref"] - r[f"anc099_nom_{corner}27"]["vref"]) / 16
        gp = (r[f"anc099_gain_{corner}_gp85"]["vref"] - r[f"anc099_nom_{corner}85"]["vref"]) / 16
        gains[corner] = dict(gc_mV=gc * 1e3, gp85_mV=gp * 1e3)
        print(f"gains {corner} gc{gc*1e3:.3f} gp85{gp*1e3:.3f} mV/code", flush=True)
    for corner in ("tt", "ss", "ff"):
        row = " ".join(f"{t}:{(r[f'anc099_nom_{corner}{t}']['vref']-1.216)*1e3:+.2f}mV/"
                       f"{r[f'anc099_nom_{corner}{t}']['idd_uA']:.0f}uA" for t in TEMPS_MC)
        print(f"nom sk3.7 {corner} {row}", flush=True)
    for corner, temp in (("tt", 27), ("ff", -40), ("ss", 105)):
        c = r[f"anc099_nom_{corner}{temp}"]["vref"]
        print(f"range sk3.7 {corner}{temp} +{(r[f'anc099_rng_{corner}{temp}_c0']['vref']-c)*1e3:.1f}/"
              f"-{(c-r[f'anc099_rng_{corner}{temp}_c255']['vref'])*1e3:.1f}mV", flush=True)
    for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27)):
        for vdd in ("3.0", "3.3", "3.6"):
            x = r[f"anc099_marg_{corner}{temp}_v{vdd}"]
            worst = sorted(x["dev"].items(), key=lambda kv: kv[1]["sat_margin_mV"])[:3]
            print(f"marg {corner}{temp} v{vdd} vref{x['vref']:.4f} spc2 "
                  f"{x['dev'].get('spc2',{}).get('sat_margin_mV',float('nan')):.0f}mV worst "
                  f"{[(d, round(v['sat_margin_mV'])) for d, v in worst]}", flush=True)
    tr = parallel([(f"anc099_tran_{c}{t}_r{ramp}", c, t, ramp, None, "bg092_cand", "")
                   for c, t, ramp in (("ff", -40, 50), ("ss", -40, 50),
                                      ("ff", -40, 1), ("ss", -40, 5000))],
                  tran_job, workers=4)
    for n, x in tr.items():
        print(n, "FAIL" if "fail" in x else
              f"vref{x['vref_final']:.4f} nb+{x['nb_peak_over_mV']:.1f}mV pp{x['vref_pp_mV']:.3f} "
              f"settle{x['settle_1mV_us']:.0f}us stEp{x['st_episodes']} relV{x['vref_at_release']} "
              f"Idd{x['idd_final_uA']:.1f}", flush=True)
    json.dump(dict(op=r, gains=gains, tran=tr),
              open(M / "results/anchor099.json", "w"), indent=1)
    print("ANCHOR099_DONE")
