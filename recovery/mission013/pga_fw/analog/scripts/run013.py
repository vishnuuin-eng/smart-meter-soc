#!/usr/bin/env python3
"""MISSION013 PGA servo/drift: diagnose 514uV/us chop drift mechanism and
compare continuous-servo / drift-compensation / periodic-reset
architectures. Bounded <=12 ngspice total, all counted in ledger.json.
Base: mission012 PGA Cf1p deck (Cs8p/Cf1p/Csv0.25p, gain 8.000,
nd est 0.527uV, SNDR20 est 86.6dB tt; servo FAIL drift 514uV/us).
Ideal chop/reset switches unless stated (MOS chop already FAIL 012).
Behavioral servo/comp elements are architecture screens, NOT transistor
implementations; noise of behavioral elements is analytic-only.
No push, write scope mission013/pga_fw/analog only."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
M012 = HERE.parents[2] / "mission012/analog"
CAP = 12
LEDGER = HERE / "ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BASE = (M012 / "decks/pga_cf1_tt_rst_step.spice").read_text()
SUBCKTS = BASE[BASE.index(".subckt bias_x"):BASE.index("\nVdd vdd 0")]
# drop ota_static (unused here) to keep decks identical-core but shorter
if ".subckt ota_static" in SUBCKTS:
    SUBCKTS = SUBCKTS[:SUBCKTS.index(".subckt ota_static")]
CORNERS = {"tt27": ("typical", 27, 3.3), "ff125": ("ff", 125, 3.6),
           "ss125": ("ss", 125, 3.0)}

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []

def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    (HERE / "decks").mkdir(exist_ok=True); (HERE / "logs").mkdir(exist_ok=True)
    (HERE / "decks" / f"{name}.spice").write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["/home/hatch/workspace/tools/ngspice/bin/ngspice",
                            "-b", str(HERE / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time() - t0
    led = ledger_load()
    led.append(dict(n=len(led) + 1, name=name, kind=kind, rc=rc,
                    wall_s=round(wall, 1)))
    LEDGER.write_text(json.dumps(led, indent=1))
    (HERE / "logs" / f"{name}.log").write_text(out[-8000:])
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s", flush=True)
    return rc, out

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines()
              if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    if "complex" in head.split("Flags:")[1].splitlines()[0]:
        raw = data.reshape(-1, 1 + 2 * nv)[:, 1:]
        arr = raw[:, 0::2] + 1j * raw[:, 1::2]
    else:
        arr = data.reshape(-1, nv + 1)[:, 1:]
    return names, arr

def chop_pwl(vdd, tstop_us, T=9.765625):
    pts, ptsb = [], []; k = 0
    while k * T < tstop_us:
        t0 = k * T
        pts += [(t0, vdd), (t0 + T/2 - 0.02, vdd), (t0 + T/2, 0),
                (t0 + T - 0.04, 0), (t0 + T - 0.02, 0)]
        ptsb += [(t0, 0), (t0 + T/2 - 0.02, 0), (t0 + T/2, 0),
                 (t0 + T/2 + 0.02, vdd), (t0 + T - 0.04, vdd),
                 (t0 + T - 0.02, 0)]
        k += 1
    pwl = lambda p: "PWL(" + " ".join(f"{t:.4f}u {v}" for t, v in p) + ")"
    return f"Vchop chop 0 {pwl(pts)}\nVchopb chop_b 0 {pwl(ptsb)}\n"

def rst_pwl(vdd, tstop_us, period_us=None, width_us=0.5):
    """Reset switch across Cf: initial 0-2us preset; if period_us,
    repeat width_us pulses starting at each period boundary."""
    if period_us is None:
        return f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n"
    pts = [(0, vdd), (1.9, vdd), (2.0, 0)]
    t = period_us
    while t < tstop_us:
        pts += [(t - 0.02, 0), (t, vdd), (t + width_us, vdd),
                (t + width_us + 0.02, 0)]
        t += period_us
    pts.append((tstop_us, 0))
    return "Vrst rst 0 PWL(" + " ".join(f"{a:.4f}u {b}" for a, b in pts) + ")\n"

PGA_NET = """
Cs vin n1 8p
Cf out n1 1p
Csv sv n1 0.25p
Cl out 0 22p
Xota {inp} n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
"""

def variant_subckts(variant):
    sub = SUBCKTS
    if variant == "input_only_chop":
        for a,b in [("Swa1 nd1a nd1c chop 0 swchop","Rwa1 nd1a nd1c 100"),
                    ("Swa3 nd2a nd2c chop 0 swchop","Rwa3 nd2a nd2c 100"),
                    ("Swb1 nd1b nd1c chop 0 swchop","Rwb1 nd1b nd1c 100"),
                    ("Swb3 nd2b nd2c chop 0 swchop","Rwb3 nd2b nd2c 100")]:
            sub = sub.replace(a,b)
        sub = re.sub(r"(?:Swa|Swb)[24] .*swchop\n","",sub)
    elif variant == "branch_only_chop":
        sub = sub.replace("Swi1 inp g1 chop 0 swchop","Rwi1 inp g1 100")
        sub = sub.replace("Swi3 inn g2 chop 0 swchop","Rwi3 inn g2 100")
        sub = re.sub(r"Swi[24] .*swchop\n","",sub)
    return sub

def pga_tran(name, corner_key="tt27", tstop_us=60, step_ns=2, T_chop=9.765625,
             chop=True, vcm=1.65, vin="1.65", sv="1.65", inp="vcm",
             extra="", rst_period=None, rst_width=0.5, fit_sine_hz=None,
             variant=None, net_override=None, sample_fit=False):
    corner, temp, vdd = CORNERS[corner_key]
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + variant_subckts(variant) +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            f"Vcm vcm 0 {vcm}\n")
    deck += chop_pwl(vdd, tstop_us, T_chop) if chop else \
        f"Vchop chop 0 {vdd}\nVchopb chop_b 0 0\n"
    deck += f"Vin vin 0 {vin}\nVsv sv 0 {sv}\n"
    deck += net_override if net_override else PGA_NET.format(inp=inp)
    deck += (".model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
             "Srst out n1 rst 0 swrst\n")
    deck += rst_pwl(vdd, tstop_us, rst_period, rst_width)
    deck += extra
    deck += (f".tran {step_ns}n {tstop_us}u 0 {step_ns}n\n.control\nrun\n"
             "set filetype=ascii\n"
             f"write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) i(vdd) "
             "v(sv) v(xota.g1) v(xota.g2)\n.endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga013")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd,
               tstop_us=tstop_us, T_chop_us=T_chop, chop=chop, vcm_V=vcm,
               variant=variant,
               rc=rc)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}.raw")
        t = arr[:, 0]; vo = arr[:, 1]; vn1 = arr[:, 2]
        ivdd = arr[:, 4]; vsv = arr[:, 5]
        g1 = arr[:, 6]; g2 = arr[:, 7]
        T = T_chop * 1e-6
        ncyc = int(tstop_us / T_chop)
        cyc = [float(vo[(t >= k*T) & (t < (k+1)*T)].mean())
               for k in range(ncyc)]
        res["cycle_means_V"] = [round(x, 6) for x in cyc]
        if ncyc >= 4:
            x = np.arange(2, ncyc) * T_chop
            res["drift_uV_per_us_cyc2end"] = round(
                float(np.polyfit(x, cyc[2:], 1)[0] * 1e6), 2)
            # late slope: second half cycles
            h = max(2, ncyc // 2)
            xh = np.arange(h, ncyc) * T_chop
            res["drift_uV_per_us_late"] = round(
                float(np.polyfit(xh, cyc[h:], 1)[0] * 1e6), 2)
            res["drift_mV_per_cycle"] = round(
                float(np.median(np.diff(cyc[2:]))) * 1e3, 4)
        m = (t >= 10e-6) & (t <= (tstop_us - 1) * 1e-6)
        res["out_mean_V"] = round(float(vo[m].mean()), 6)
        res["out_min_V"] = round(float(vo[m].min()), 4)
        res["out_max_V"] = round(float(vo[m].max()), 4)
        res["out_pp_mV"] = round(float((vo[m].max() - vo[m].min()) * 1e3), 3)
        # ripple within a late chop cycle (exclude reset window if any)
        seg = vo[(t >= (ncyc-2)*T + 1e-6) & (t < (ncyc-1)*T)]
        if len(seg):
            res["late_cycle_pp_mV"] = round(float((seg.max()-seg.min())*1e3), 3)
            res["late_cycle_mean_V"] = round(float(seg.mean()), 6)
        res["n1_mean_V"] = round(float(vn1[m].mean()), 6)
        res["g1_mean_V"] = round(float(g1[m].mean()), 6)
        res["g2_mean_V"] = round(float(g2[m].mean()), 6)
        res["sv_final_V"] = round(float(vsv[-1]), 4)
        res["idd_mean_uA"] = round(float(-ivdd[m].mean() * 1e6), 2)
        res["power_mW"] = round(float(-ivdd[m].mean() * vdd * 1e3), 4)
        if fit_sine_hz:
            # least-squares sine fit on out, t>200us, excluding 1us
            # after each reset pulse start (rst_period grid)
            if sample_fit:
                cyc_t, cyc_v = [], []
                for k in range(int(tstop_us / T_chop)):
                    sel = (t >= (k+1)*T - 0.30e-6) & (t <= (k+1)*T - 0.05e-6)
                    if sel.sum() >= 3:
                        cyc_t.append(t[sel].mean()); cyc_v.append(vo[sel].mean())
                t, vo = np.array(cyc_t), np.array(cyc_v)
                res["sampled_out_V"] = [round(float(x),6) for x in vo[::20]]
            mm = t > 200e-6
            if rst_period:
                ph = np.mod(t * 1e6, rst_period)
                mm &= ~((ph < 1.2) & (t > rst_period * 1e-6))
            w = 2 * math.pi * fit_sine_hz
            A = np.column_stack([np.sin(w*t[mm]), np.cos(w*t[mm]),
                                 np.ones(mm.sum()), t[mm] * 1e6])
            coef, *_ = np.linalg.lstsq(A, vo[mm], rcond=None)
            res["sine_fit_amp_V"] = round(float(math.hypot(coef[0], coef[1])), 6)
            res["sine_fit_gain_vs_20mVpk"] = round(
                float(math.hypot(coef[0], coef[1])) / 0.020, 3)
            res["sine_fit_offset_V"] = round(float(coef[2]), 6)
            res["sine_fit_slope_uV_per_us"] = round(float(coef[3] * 1e6), 3)
            resid = vo[mm] - A @ coef
            res["sine_fit_resid_rms_mV"] = round(
                float(np.sqrt((resid**2).mean()) * 1e3), 3)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE / "decks" / f"{name}.raw"
    if p.exists(): p.unlink()
    return res

BATCHES = {
 # --- diagnosis: mechanism ---
 "diag1": lambda: [
    pga_tran("d1_tt_base_rst"),                                  # replicate
    pga_tran("d2_tt_fchop_half", tstop_us=120, T_chop=19.53125), # f/2
    pga_tran("d3_tt_nochop", chop=False),                        # static
 ],
 "diag3": lambda: [
    pga_tran("d6_tt_input_only_chop", variant="input_only_chop"),
    pga_tran("d7_tt_branch_only_chop", variant="branch_only_chop"),
 ],
 "diag2": lambda: [
    pga_tran("d4_tt_vcm_p2mv", vcm=1.652),   # inp offset +2mV
    pga_tran("d5_tt_vcm_m2mv", vcm=1.648),   # inp offset -2mV
 ],
}
# architecture batches are added after diagnosis sign/slope is known
# (see run013_arch.py imported below if present)
try:
    import run013_arch
    BATCHES.update(run013_arch.make_batches(pga_tran))
except ImportError:
    pass

if __name__ == "__main__":
    batch = sys.argv[1]
    results = BATCHES[batch]()
    (HERE / f"results_{batch}.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
