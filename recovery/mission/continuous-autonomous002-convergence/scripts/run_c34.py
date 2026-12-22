#!/usr/bin/env python3
"""C34 SCR-stagger K/Q campaign. Cap 36, planned 31, stop on any rc!=0
(next batch not launched), ledger pre-incremented, no identical retry.
Usage: run_c34.py --selfcheck | --run"""
import hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import read_raw, interp_ns, transitions, kq, identical_cycle_diff, drift

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
DECKS = os.path.join(ROOT, "decks"); LOGS = os.path.join(ROOT, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
CAP = 36; NGSPICE = "/usr/bin/ngspice"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
sys.path.insert(0, os.path.join(MISSION, "day2-shared-bias", "scripts"))
import harness2 as H
from harness2 import GEOM, as_dict

# Geometry/bias verbatim from continuous-b-v2-exec/scripts/bv2.py
def bias_subckt(s, name="bias_x"):
    d = as_dict(s); Wf, Lf = d["Wfold"], d["Lfold"]; Wr = Wf / 5.0
    fw = d.get("Wref_finger", Wr / 2); fm = int(round(Wr / fw))
    ref = lambda nm, d_, g, ss, b: (f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode = d.get("bias_mode", "R"); scale = d.get("src_scale", 1.0); sink = d.get("sink_scale", 1.0)
    L = [f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
         "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
         ref("mbnr", "pb_fold", "pb_fold", "vss", "vss")]
    if mode == "R": L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode == "REG": L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
    if mode == "REG":
        mw, mm = d.get("mbncs_finger", (10, int(round(d["Wmbncs"] / 10))))
        L.append(f"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w={mw:g}u l=4u m={mm} par={mm}")
        rm = d.get("mbnref_m", fm)
        L.append(f"Xmbnref nx nx vss vss nfet_03v3 w={fw:g}u l={Lf:g}u m={rm} par={rm}")
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        pm = d.get("mbpcs_m", 12)
        L.append(f"Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m={pm} par={pm}")
    else:
        L.append(H._dev("mbncs", "nb_cascn", "nb_cascn", "nx", "vss", "nfet_03v3", d["Wmbncs"], 4))
        L.append(ref("mbnref", "nx", "pb_fold", "vss", "vss"))
        L.append("Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        L.append("Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4")
    if mode == "R": L.append(f"Rpb pb_cascp vss {d.get('Rpb_k', 162.):g}k")
    elif mode == "REG": L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw*sink:g}u l={Lf:g}u m={fm} par={fm}")
    L.append(".ends " + name)
    return "\n".join(L) + "\n"

C = as_dict(GEOM["C"]); Bgeom = {**as_dict(GEOM["B"]), "Wref_finger": 10.}
F5 = {**C, "Wmsrc": 30., "Wmcasc": 120., "Rnb_k": 140.}
C05 = {**F5, "bias_mode": "REG", "Wmbncs": 120., "src_scale": 0.5}
VAR = {"F5": F5, "candB": Bgeom, "C05": C05}
CORNERS = {"tt": ("typical", 3.3, None), "cold": ("ss", 3.0, -40),
           "hot": ("ff", 3.6, 125)}
ROWS = [("C05", "tt"), ("C05", "cold"), ("candB", "tt"), ("candB", "cold"),
        ("candB", "hot"), ("F5", "tt"), ("F5", "cold"), ("F5", "hot")]
TOL = {"TOL1": (".options reltol=1e-5 abstol=1e-12 vntol=1e-7", "0.1n"),
       "TOL2": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8", "0.05n"),
       "gearTOL2": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8 method=gear", "0.05n"),
       "default": ("", "0.5n")}
CYCLES = 7  # cycle0 conditioning + extract 1..6
SAVE = "v(out) v(n1) v(nb_cascn) v(pb_fold) v(phi1) v(vin)"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ic_for_row(subj, ckey):
    """IC from archived triple-exec raw (out/n1/nb_cascn @32850ns) +
    archived OP print (internal nodes). Cached in ic.json."""
    cache_p = os.path.join(ROOT, "ic.json")
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    key = f"{subj}_{ckey}"
    if key in cache:
        return cache[key]
    raw = os.path.join(MISSION, "continuous-b-triple-exec/decks",
                       f"p1_sc_{key}_a10.raw")
    log = os.path.join(MISSION, "continuous-b-triple-exec/logs",
                       f"p1_sc_{key}_a10.log")
    names, arr = read_raw(raw)
    t_ns = 32850.0  # 10 ns before cycle-10 phi1 (32860), out low
    vals = {c: interp_ns(names, arr, c, t_ns)
            for c in ("v(out)", "v(n1)", "v(nb_cascn)")}
    op = {}
    for line in open(log, errors="replace"):
        m = re.match(r"\s*(v\([\w.]+\))\s*=\s*([-\d.e+]+)", line)
        if m:
            op[m.group(1)] = float(m.group(2))
    need = ["v(pb_fold)", "v(pb_tail)", "v(pb_cascp)", "v(xota.nt)",
            "v(xota.nd1)", "v(xota.nd2)", "v(xota.na)", "v(xota.nb)",
            "v(xota.no)"]
    assert all(k in op for k in need), (key, op.keys())
    ic = (f"v(out)={vals['v(out)']:.10g} v(n1)={vals['v(n1)']:.10g} "
          f"v(ns)=1.65 v(nd)=1.65 v(nb1)={vals['v(n1)']:.10g} "
          f"v(nb_cascn)={vals['v(nb_cascn)']:.10g} "
          + " ".join(f"{k}={op[k]:.10g}" for k in need)
          + " v(xbg.nx)=1.0 v(xbg.px)=2.6")
    cache[key] = {"ic": ic, "raw": raw, "raw_sha256": sha_file(raw),
                  "log": log, "sample_t_ns": t_ns, "sampled": vals,
                  "op_internal": {k: op[k] for k in need},
                  "approx": "ns=nd=1.65 nb1=n1 xbg.nx=1.0 xbg.px=2.6"}
    json.dump(cache, open(cache_p, "w"), indent=1)
    return cache[key]


def deck(name, subj, ckey, vinj_mv, tol="TOL1", stagger_ns=200.0):
    corner, vdd, temp = CORNERS[ckey]
    opts, maxstep = TOL[tol]
    s = VAR[subj]
    phi1 = ["0 0"]; phi2 = ["0 3.3", "524n 3.3", "526n 0"]
    vin = ["0 1.25"]
    for c in range(CYCLES):
        base = 600.0 + c * 3286.0
        phi1 += [f"{base:g}n 0", f"{base+2:g}n 3.3",
                 f"{base+534:g}n 3.3", f"{base+536:g}n 0"]
        phi2 += [f"{base+610:g}n 0", f"{base+612:g}n 3.3"]
        if c < CYCLES - 1:
            phi2 += [f"{base+3210:g}n 3.3", f"{base+3212:g}n 0"]
        lo_hi = (c % 2 == 0)
        vin += [f"{base-stagger_ns:g}n {1.25 if lo_hi else 2.05}",
                f"{base-stagger_ns+1:g}n {2.05 if lo_hi else 1.25}"]
    tstop = 600.0 + (CYCLES - 1) * 3286.0 + 610 + 2600 + 50
    phi1.append(f"{tstop:g}n 0"); phi2.append(f"{tstop:g}n 3.3")
    vin.append(f"{tstop:g}n {vin[-1].split()[1]}")
    return (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n"
            + (f".options temp={temp}\n" if temp is not None else "")
            + (opts + "\n" if opts else "")
            + bias_subckt(s) + H.ota_subckt(s)
            + f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
              "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            + f"* C34 SCR stagger subj={subj} corner={ckey} vinj={vinj_mv}mV "
              f"tol={tol} stagger_start_lead={stagger_ns:g}ns "
              f"vin_completion_lead={stagger_ns-1:g}ns cycles={CYCLES}\n"
            + "Vcm vcm 0 1.65\n"
            + f"Vinj inp_ota vcm {vinj_mv*1e-3:.9g}\n"
            + "Xota inp_ota n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x\n"
              "Cs ns nb1 2p\nCd nd nb1 2p\nCf out n1 4p\nCl out 0 1p\n"
              ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
              "S1 ns vin phi1 0 swmod\nS2 ns vcm phi2 0 swmod\n"
              "S3 nb1 vcm phi1 0 swmod\nS1d nd vdac phi1 0 swmod\n"
              "S2d nd vcm phi2 0 swmod\nS4 nb1 n1 phi2 0 swmod\n"
              "Srst out n1 rst 0 swmod\n"
            + f"Vin vin 0 PWL({' '.join(vin)})\nVdac vdac 0 1.65\n"
            + f"Vphi1 phi1 0 PWL({' '.join(phi1)})\n"
            + f"Vphi2 phi2 0 PWL({' '.join(phi2)})\nVrst rst 0 0\n"
            + f".ic {ic_for_row(subj, ckey)['ic']}\n"
            + f".tran 0.5n {tstop:g}n 0 {maxstep} uic\n.control\n"
              "set numdgt=10\nrun\nset filetype=ascii\n"
            + f"write {DECKS}/{name}.raw {SAVE}\n.endc\n.end\n")


PLAN = []
for subj, ckey in ROWS:
    for tag, vinj in (("im05", -0.5), ("base", 0.0), ("ip05", 0.5)):
        PLAN.append((f"c34_{subj}_{ckey}_{tag}_tol1", subj, ckey, vinj, "TOL1", 200.0))
PLAN += [("c34_C05_cold_base_tol2", "C05", "cold", 0.0, "TOL2", 200.0),
         ("c34_F5_hot_base_tol2", "F5", "hot", 0.0, "TOL2", 200.0),
         ("c34_F5_hot_base_geartol2", "F5", "hot", 0.0, "gearTOL2", 200.0),
         ("c34_C05_cold_base_default", "C05", "cold", 0.0, "default", 200.0),
         ("c34_F5_hot_base_default", "F5", "hot", 0.0, "default", 200.0),
         ("c34_F5_hot_base_stag100", "F5", "hot", 0.0, "TOL1", 100.0),
         ("c34_F5_hot_base_stag400", "F5", "hot", 0.0, "TOL1", 400.0),
         # Amendment 1: default negative controls at sensitive Vinj=-0.5
         ("c34_F5_hot_im05_default", "F5", "hot", -0.5, "default", 200.0),
         ("c34_C05_cold_im05_default", "C05", "cold", -0.5, "default", 200.0)]
assert len(PLAN) == 33 and len({p[0] for p in PLAN}) == 33


def selfcheck():
    # F5_hot subckts vs prior SCR deck (provenance, 0 ngspice)
    prior = open(os.path.join(MISSION, "continuous-autonomous-convergence",
                              "decks/cx4_stagger_tol2.spice")).read()
    i, j = prior.index(".subckt bias_x"), prior.index(".ends ota_x") + len(".ends ota_x")
    mine = bias_subckt(VAR["F5"]) + H.ota_subckt(VAR["F5"])
    assert mine.strip() == prior[i:j].strip(), "F5 subckt mismatch vs prior SCR"
    for name, subj, ckey, vinj, tol, stag in PLAN:
        b = deck(name, subj, ckey, vinj, tol, stag)
        assert f"vin_completion_lead={stag-1:g}ns" in b
        assert "400n 1.25 401n 2.05" in b if stag == 200 else True
        if tol == "TOL1":
            assert "reltol=1e-5 abstol=1e-12 vntol=1e-7" in b and "0 0.1n uic" in b
        if tol == "default":
            assert "reltol" not in b
    print(f"SELFCHECK PASS plan={len(PLAN)} cap={CAP} F5 subckts verbatim vs prior SCR")


def run():
    led_p = os.path.join(ROOT, "ledger.json"); res_p = os.path.join(ROOT, "results.json")
    led = json.load(open(led_p)) if os.path.exists(led_p) else {
        "cap": CAP, "planned": len(PLAN), "counts": {"total": 0}, "entries": [],
        "counting_rule": "every ngspice invocation=1 vs cap36 pre-incremented incl "
                         "failures; stop all remaining on any rc!=0; no identical "
                         "retry; unspent expires",
        "authority": "MISSION002 C34; DESIGN.md pre-registered; PhaseB147 HOLD; no push"}
    res = json.load(open(res_p)) if os.path.exists(res_p) else {"decks": {}}
    todo = [p for p in PLAN if p[0] not in res["decks"]]
    stopped = None
    for i in range(0, len(todo), 3):
        batch = todo[i:i + 3]
        jobs = []
        for name, subj, ckey, vinj, tol, stag in batch:
            if led["counts"]["total"] >= CAP:
                stopped = "cap36"; break
            body = deck(name, subj, ckey, vinj, tol, stag)
            open(os.path.join(DECKS, name + ".spice"), "w").write(body)
            led["counts"]["total"] += 1
            entry = {"n": led["counts"]["total"], "name": name, "status": "running",
                     "deck_sha256": hashlib.sha256(body.encode()).hexdigest()}
            led["entries"].append(entry)
            jobs.append((name, entry))
            print(f"[cap {led['counts']['total']}/{CAP}] {name}", flush=True)
        json.dump(led, open(led_p, "w"), indent=1)
        if stopped:
            break
        def one(name):
            t0 = time.time()
            try:
                r = subprocess.run([NGSPICE, "-b", os.path.join(DECKS, name + ".spice")],
                                   cwd=DECKS, capture_output=True, text=True, timeout=600)
                return name, r.returncode, r.stdout + r.stderr, round(time.time() - t0, 3)
            except subprocess.TimeoutExpired as ex:
                out = ex.stdout.decode(errors="replace") if isinstance(ex.stdout, bytes) else (ex.stdout or "")
                return name, "timeout", out + "\nTIMEOUT\n", round(time.time() - t0, 3)
        with ThreadPoolExecutor(max_workers=3) as ex:
            for name, rc, log, wall in ex.map(one, [n for n, _ in jobs]):
                open(os.path.join(LOGS, name + ".log"), "w").write(log)
                entry = dict(jobs)[name]
                entry.update(status="done", rc=rc, wall_s=wall)
                d = {"rc": rc, "wall_s": wall, "deck_sha256": entry["deck_sha256"]}
                m = re.search(r'Timestep too small; time = ([0-9.e+-]+).*?node "([^"]+)"', log)
                if m:
                    d["abort"] = {"time_s": float(m.group(1)), "node": m.group(2)}
                raw = os.path.join(DECKS, name + ".raw")
                if rc == 0 and os.path.exists(raw):
                    names, arr = read_raw(raw)
                    d["transitions"] = transitions(names, arr, range(CYCLES))
                    d["out_absmax_v"] = float(abs(arr[:, names.index("v(out)")]).max())
                res["decks"][name] = d
                print(name, "rc", rc, "wall", wall,
                      [(r["cycle"], round(r["e_long_uv"], 3))
                       for r in d.get("transitions", [])[1:]], flush=True)
                if rc != 0:
                    stopped = f"rc!=0 on {name}"
        json.dump(led, open(led_p, "w"), indent=1)
        json.dump(res, open(res_p, "w"), indent=1)
        if stopped:
            print("STOP", stopped, "spent", led["counts"]["total"], flush=True)
            break
    print("DONE spent", led["counts"]["total"], "/", CAP, "stopped:", stopped)
    return 1 if stopped else 0


def analyse():
    res = json.load(open(os.path.join(ROOT, "results.json")))["decks"]
    bv2 = json.load(open(os.path.join(MISSION, "continuous-b-v2-exec/results.json")))
    out = {"rows": {}, "crosschecks": {}}
    for subj, ckey in ROWS:
        key = f"{subj}_{ckey}"
        names = {t: f"c34_{key}_{t}_tol1" for t in ("im05", "base", "ip05")}
        if not all(n in res and res[n]["rc"] == 0 for n in names.values()):
            out["rows"][key] = {"status": "incomplete",
                                "present": [n for n in names.values() if n in res]}
            continue
        reused = bv2["phaseA_reused"][key]
        arch_k = bv2["phaseA_K_rows"].get(key)
        r = kq(res[names["im05"]]["transitions"], res[names["base"]]["transitions"],
               res[names["ip05"]]["transitions"], 0.5, reused["vos_fol_mv"],
               k_archived=arch_k["K_row_uv_per_mv"] if arch_k else None)
        r["archived"] = {"e_base_uv_j0_j7": reused["e_long_uv"],
                         "vos_fol_mv": reused["vos_fol_mv"],
                         "Q_nominal_uv": reused["Q_nominal_uv"],
                         "K_row_uv_per_mv": arch_k["K_row_uv_per_mv"] if arch_k else None,
                         "K_even_mean": arch_k["K_even_mean"] if arch_k else None,
                         "K_odd_mean": arch_k["K_odd_mean"] if arch_k else None,
                         "Q_direct_Kmeas_uv": arch_k["Q_direct_Kmeas_uv"] if arch_k else None,
                         "midpoint_absmax_uv": arch_k["midpoint_absmax_uv"] if arch_k else None}
        # parity-mean e_base comparison (archived j even=rising s+1, odd=falling)
        arch_e = reused["e_long_uv"]
        r["e_base_parity_mean_new_uv"] = {
            "rising": sum(r["e_base_uv"][c] for c in (2, 4, 6)) / 3,
            "falling": sum(r["e_base_uv"][c] for c in (1, 3, 5)) / 3}
        r["e_base_parity_mean_archived_uv"] = {
            "rising": sum(arch_e[0::2]) / 4, "falling": sum(arch_e[1::2]) / 4}
        r["e_base_parity_mean_diff_uv"] = {
            p: r["e_base_parity_mean_new_uv"][p] - r["e_base_parity_mean_archived_uv"][p]
            for p in ("rising", "falling")}
        out["rows"][key] = r
    pairs = [("C05_cold tol2-tol1", "c34_C05_cold_base_tol1", "c34_C05_cold_base_tol2"),
             ("F5_hot tol2-tol1", "c34_F5_hot_base_tol1", "c34_F5_hot_base_tol2"),
             ("F5_hot geartol2-tol1", "c34_F5_hot_base_tol1", "c34_F5_hot_base_geartol2"),
             ("C05_cold default-tol1", "c34_C05_cold_base_tol1", "c34_C05_cold_base_default"),
             ("F5_hot default-tol1", "c34_F5_hot_base_tol1", "c34_F5_hot_base_default"),
             ("F5_hot stag100-stag200", "c34_F5_hot_base_tol1", "c34_F5_hot_base_stag100"),
             ("F5_hot stag400-stag200", "c34_F5_hot_base_tol1", "c34_F5_hot_base_stag400"),
             ("F5_hot im05 default-tol1", "c34_F5_hot_im05_tol1", "c34_F5_hot_im05_default"),
             ("C05_cold im05 default-tol1", "c34_C05_cold_im05_tol1", "c34_C05_cold_im05_default")]
    for label, a, b in pairs:
        if a in res and b in res and res[a]["rc"] == 0 and res[b]["rc"] == 0:
            diff = identical_cycle_diff(res[a]["transitions"], res[b]["transitions"])
            out["crosschecks"][label] = {
                "per_cycle_diff_uv": diff,
                "max_abs_uv": max(abs(v) for v in diff.values()),
                "rising_cycles246_uv": [diff[c] for c in (2, 4, 6)],
                "falling_cycles135_uv": [diff[c] for c in (1, 3, 5)]}
    # mismatch classification per CONTRACT §9
    for key, r in out["rows"].items():
        if "Q_uv" not in r:
            continue
        physical = not r["within_limits"]
        arch_q = r["archived"]["Q_direct_Kmeas_uv"] or r["archived"]["Q_nominal_uv"]
        material = (abs(r["Q_uv"] - arch_q) > 10.0
                    or max(abs(v) for v in r["e_base_parity_mean_diff_uv"].values()) > 10.0
                    or (r["archived"]["K_row_uv_per_mv"] is not None
                        and abs(r["K_row_uv_per_mv"] - r["archived"]["K_row_uv_per_mv"]) > 5.0))
        r["classification"] = ("both" if physical and material else
                               "physical" if physical else
                               "numerical" if material else "none/converged-agrees")
        r["classification_basis"] = {"physical_QDT_violation": physical,
                                     "material_archived_diff": material,
                                     "archived_Q_uv": arch_q}
    json.dump(out, open(os.path.join(ROOT, "analysis.json"), "w"), indent=1)
    for key, r in out["rows"].items():
        if "Q_uv" in r:
            print(key, f"K={r['K_row_uv_per_mv']:.3f} Kr={r['K_parity']['rising']['K_mean']:.3f} "
                  f"Kf={r['K_parity']['falling']['K_mean']:.3f} m={r['midpoint_absmax_uv']:.3f} "
                  f"Q6={r['Q_uv']:.3f} D={r['D_uv']:.3f} tail={r['tail_absmax_uv']:.3f} "
                  f"class={r['classification']}")
        else:
            print(key, r)
    for label, c in out["crosschecks"].items():
        print(label, "maxabs", round(c["max_abs_uv"], 6),
              {k: round(v, 4) for k, v in c["per_cycle_diff_uv"].items()})
    return 0


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
    elif "--run" in sys.argv:
        selfcheck(); sys.exit(run())
    elif "--analyse" in sys.argv:
        sys.exit(analyse())
    else:
        print(__doc__); sys.exit(2)
