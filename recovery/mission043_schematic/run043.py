"""Mission043 schematic slice. I_merge_GH tail24/L1 in8/L2 fold8/L6 ncasc6/L3
pmir6/L2 pcas8/L2 (Wunit10, diode3 ipb9 inb11.5). Imports mission041 run041
(->mission040 run040) unchanged; integrated decks/fixtures identical to 042.
(1) NCASC bulk=vss vs bulk=nd1c/nd2c: OP/AC/noise-est/D-nominal both.
(2) CM/settle 2.05V ss105/3.0V core-only screens: base PMOS, NMOS-input
mirrored, naive complementary, NMOS-SF level-shift. OP/AC/noise/slew.
(3) Dedicated BW-limited PGAx8 noise: core variants (in24, Itail72/144)
noise+AC ss105, chopped folding estimate beta=1/9 + 1-pole LPF fc sweep,
resistive-feedback PGA AC/noise direct decks. COMPUTED estimate, fnoicor=1,
kT/C excluded from folding (arithmetic separately), NOT tran-noise.
(4) Trim MC under bulk=vss: tt family (cal tt105 -> tt105/tt27/ttm40),
room-trim transfer ff/ss (cal ff27/ss27 -> hot/cold), plus ff/ss hot-cal MC
bulk=vss (042-physical mandatory rerun). Seeds101-111, gate |mean|+3sd<=500
and max<=500 uV. No spec weakening. No zip/push (parent)."""
import pathlib, json, math, re, shutil, subprocess, sys, time, concurrent.futures
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M43 = B / "mission043_schematic"
sys.path.insert(0, str(B / "mission041_schematic"))
import run041 as M41
R = M41.R
PDK = R.PDK
p = dict(M41.BASE); p.update(M41.CANDS["I_merge_GH"])
R.PARAMS.clear(); R.PARAMS.update(p)
SEEDS = list(range(101, 112))
ORIG_OTA = M41.ota_sub

def set_variant(sub, bulk):
    d = M43 / sub
    for s in ("decks", "logs", "raw"):
        (d / s).mkdir(parents=True, exist_ok=True)
    R.M = d
    def ota():
        t = ORIG_OTA()
        if bulk == "vss":
            t = t.replace("Xmnc1 na nb_cascn nd1c nd1c", "Xmnc1 na nb_cascn nd1c vss")
            t = t.replace("Xmnc2 out nb_cascn nd2c nd2c", "Xmnc2 out nb_cascn nd2c vss")
            assert "nd1c vss" in t and "nd2c vss" in t
        return t
    R.ota_sub = ota
    R.PARAMS["cm"] = 1.65
    return d

def op_margins(name):
    v = R.log_vals(name)
    marg = {d: round((abs(v[f"@m.xota.{d}.m0[vds]"]) - abs(v[f"@m.xota.{d}.m0[vgs]"] - v[f"@m.xota.{d}.m0[vth]"])) * 1000, 1)
            for d in R.DEVICES}
    gm = {d: round(v[f"@m.xota.{d}.m0[gm]"] * 1e6, 1) for d in R.DEVICES}
    return dict(idd_mA=round(-v["i(vdd)"] * 1000, 4), vout=round(v["v(out)"], 4),
                vos_uV=round((v["v(inp)"] - v["v(out)"]) * 1e6, 1),
                margins_mV=marg, min_core_mV=min(marg.values()),
                min_dev=min(marg, key=marg.get), tail_margin_mV=marg["xmtail"],
                gm_uS=gm, nt_V=round(v["v(xota.nt)"], 4))

def save(name, obj):
    (M43 / name).write_text(json.dumps(obj, indent=1))
    print("saved", name, flush=True)

# ---------------- Phase 1: bulk nd vs vss ----------------
def phase1_variant(sub, bulk):
    set_variant(sub, bulk)
    bad = []
    names = [R.op_deck(c) for c in ("tt27", "ss105", "ssm40", "ff105", "ffm40")]
    bad += R.run_all(names, sub + " op")
    op = {c: op_margins(f"op_{c}") for c in ("tt27", "ss105", "ssm40", "ff105", "ffm40")}
    names = [R.ac_deck(c, "ac") for c in ("tt27", "ss105", "ff105")]
    names += [R.ac_deck(c, "noise") for c in ("tt27", "ss105", "ff105")]
    bad += R.run_all(names, sub + " ac/noise")
    ac = {c: R.ac_metrics(c) for c in ("tt27", "ss105", "ff105")}
    res = {}
    R.phase_noise(res)
    fold = res["noise_fold_estimate"]
    # D nominal + cal + trim nominal
    names = [R.d_deck(f"d_nom_code0_{c}", c, 0, gen_ic=R.gen_ic(c))
             for c in ("ff105", "ffm40", "ss105", "ssm40", "tt27")]
    names.append(R.d_deck("d_nom_codep8_ff105", "ff105", 8, gen_ic=R.gen_ic("ff105")))
    names.append(R.d_deck("d_nom_codem8_ss105", "ss105", -8, gen_ic=R.gen_ic("ss105")))
    bad += R.run_all(names, sub + " dnom")
    dn = {n: R.D_of(n) for n in names}
    lsb_ff = (dn["d_nom_codep8_ff105"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]) / 8
    lsb_ss = (dn["d_nom_codem8_ss105"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]) / -8
    span_ff = dn["d_nom_code0_ffm40"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]
    span_ss = dn["d_nom_code0_ssm40"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]
    cal = dict(lsb_ff105_uv=round(lsb_ff, 2), lsb_ss105_uv=round(lsb_ss, 2),
               span_ff_uv=round(span_ff, 1), span_ss_uv=round(span_ss, 1),
               target_ff_uv=round(-span_ff / 2, 1), target_ss_uv=round(-span_ss / 2, 1))
    codes = {"ff": max(-31, min(31, round((-span_ff / 2 - dn["d_nom_code0_ff105"]["D_uv"]) / lsb_ff))),
             "ss": max(-31, min(31, round((-span_ss / 2 - dn["d_nom_code0_ss105"]["D_uv"]) / lsb_ss)))}
    names2 = [R.d_deck(f"d_nom_trim_{c}", c, codes[c[:2]], gen_ic=R.gen_ic(c))
              for c in ("ff105", "ffm40", "ss105", "ssm40")]
    bad += R.run_all(names2, sub + " dnom trim")
    trim = {n: R.D_of(n) for n in names2}
    return dict(bulk=bulk, bad=bad, op=op, ac=ac, noise_fold=fold,
                d_nominal=dict(code0=dn, trim_cal=cal, nominal_codes=codes, trim=trim))

def phase1():
    out = {}
    out["bulk_nd"] = phase1_variant("bulk_nd", "nd")
    print("BULK_ND ac", out["bulk_nd"]["ac"], "cal", out["bulk_nd"]["d_nominal"]["trim_cal"], flush=True)
    out["bulk_vss"] = phase1_variant("bulk_vss", "vss")
    print("BULK_VSS ac", out["bulk_vss"]["ac"], "cal", out["bulk_vss"]["d_nominal"]["trim_cal"], flush=True)
    for c in ("tt27", "ss105", "ff105"):
        a, b = out["bulk_nd"], out["bulk_vss"]
        print(c, "dGain", round(b["ac"][c]["gain_dB"] - a["ac"][c]["gain_dB"], 2),
              "dUGB", round(b["ac"][c]["ugb_MHz"] - a["ac"][c]["ugb_MHz"], 3),
              "dPM", round(b["ac"][c]["pm_deg"] - a["ac"][c]["pm_deg"], 1),
              "noise nd/vss uV", a["noise_fold"][c]["chopped_sampled_instant_10_500_uV_OTAref"],
              b["noise_fold"][c]["chopped_sampled_instant_10_500_uV_OTAref"],
              "Sth nd/vss", round(a["noise_fold"][c]["Sth_nVrtHz"], 2), round(b["noise_fold"][c]["Sth_nVrtHz"], 2), flush=True)
    save("results_phase1_bulk.json", out)
    return out

# ---------------- Phase 4: trim MC bulk=vss ----------------
def mc_family(tag, cal_corner, lsb, target, eval_corners):
    """code0 MC at cal_corner -> codes -> trimmed at eval_corners (same seeds)."""
    names = [R.d_deck(f"d_{tag}_code0_s{s}_{cal_corner}", cal_corner, 0, seed=s,
                      gen_ic=R.gen_ic(cal_corner)) for s in SEEDS]
    bad = R.run_all(names, tag + " code0")
    d0 = {s: R.D_of(f"d_{tag}_code0_s{s}_{cal_corner}") for s in SEEDS}
    codes = {s: max(-31, min(31, round((target - d0[s]["D_uv"]) / lsb))) for s in SEEDS}
    names2 = [R.d_deck(f"d_{tag}_trim_s{s}_{c}", c, codes[s], seed=s, gen_ic=R.gen_ic(c))
              for s in SEEDS for c in eval_corners]
    bad += R.run_all(names2, tag + " trim")
    dt = {(s, c): R.D_of(f"d_{tag}_trim_s{s}_{c}") for s in SEEDS for c in eval_corners}
    st = {f"code0_{cal_corner}": R.stats([d0[s]["D_uv"] for s in SEEDS])}
    for c in eval_corners:
        st[f"trim_{c}"] = R.stats([dt[s, c]["D_uv"] for s in SEEDS])
    per = []
    for s in SEEDS:
        row = dict(seed=s, code=codes[s], code0_cal=d0[s]["D_uv"])
        for c in eval_corners:
            row[f"trim_{c}"] = dt[s, c]["D_uv"]
            row[f"nd_max_{c}"] = max(dt[s, c]["nd1a_max_V"], dt[s, c]["nd2a_max_V"])
            row[f"nd_min_{c}"] = min(dt[s, c]["nd1a_min_V"], dt[s, c]["nd2a_min_V"])
        per.append(row)
    print(tag, "codes", [codes[s] for s in SEEDS],
          {k: (v["mean"], v["sd"], v["screen"], v["maxabs"], v["gate_pass"]) for k, v in st.items()}, flush=True)
    return dict(tag=tag, cal_corner=cal_corner, lsb_uv=lsb, target_uv=target,
                eval_corners=eval_corners, codes={str(k): v for k, v in codes.items()},
                code_range=[min(codes.values()), max(codes.values())],
                clipped=bool(any(abs(v) >= 31 for v in codes.values())),
                stats=st, per_seed=per, bad=bad)

def phase4():
    set_variant("bulk_vss", "vss")
    p1 = json.loads((M43 / "results_phase1_bulk.json").read_text())["bulk_vss"]
    cal = p1["d_nominal"]["trim_cal"]
    bad = []
    # extra OP corners for gen_ic
    names = [R.op_deck(c) for c in ("tt105", "ttm40", "ff27", "ss27")]
    bad += R.run_all(names, "bulk_vss op extra")
    opx = {c: op_margins(f"op_{c}") for c in ("tt105", "ttm40", "ff27", "ss27")}
    # nominal D for tt span/LSB + room LSBs
    names = [R.d_deck(f"d_nom_code0_{c}", c, 0, gen_ic=R.gen_ic(c))
             for c in ("tt105", "ttm40", "ff27", "ss27")]
    names += [R.d_deck("d_nom_codep8_tt105", "tt105", 8, gen_ic=R.gen_ic("tt105")),
              R.d_deck("d_nom_codep8_ff27", "ff27", 8, gen_ic=R.gen_ic("ff27")),
              R.d_deck("d_nom_codep8_ss27", "ss27", 8, gen_ic=R.gen_ic("ss27")),
              R.d_deck("d_nom_codep8_tt27", "tt27", 8, gen_ic=R.gen_ic("tt27"))]
    bad += R.run_all(names, "bulk_vss dnom extra")
    dn = {n: R.D_of(n) for n in names}
    dn["d_nom_code0_tt27"] = p1["d_nominal"]["code0"]["d_nom_code0_tt27"]
    lsb_tt105 = (dn["d_nom_codep8_tt105"]["D_uv"] - dn["d_nom_code0_tt105"]["D_uv"]) / 8
    lsb_ff27 = (dn["d_nom_codep8_ff27"]["D_uv"] - dn["d_nom_code0_ff27"]["D_uv"]) / 8
    lsb_ss27 = (dn["d_nom_codep8_ss27"]["D_uv"] - dn["d_nom_code0_ss27"]["D_uv"]) / 8
    lsb_tt27 = (dn["d_nom_codep8_tt27"]["D_uv"] - dn["d_nom_code0_tt27"]["D_uv"]) / 8
    span_tt = dn["d_nom_code0_ttm40"]["D_uv"] - dn["d_nom_code0_tt105"]["D_uv"]
    calx = dict(lsb_tt105_uv=round(lsb_tt105, 2), lsb_tt27_uv=round(lsb_tt27, 2),
                lsb_ff27_uv=round(lsb_ff27, 2), lsb_ss27_uv=round(lsb_ss27, 2),
                span_tt_uv=round(span_tt, 1), target_tt_uv=round(-span_tt / 2, 1),
                nom_D={k: v["D_uv"] for k, v in dn.items()})
    print("CALX", calx, flush=True)
    out = dict(bad=bad, op_extra=opx, cal_extra=calx, cal_phase1=cal)
    # room-trim transfer: cal at 27C process corner, target = nominal -span/2
    out["ff_roomcal"] = mc_family("ff_roomcal", "ff27", calx["lsb_ff27_uv"],
                                  cal["target_ff_uv"], ["ff105", "ffm40"])
    out["ss_roomcal"] = mc_family("ss_roomcal", "ss27", calx["lsb_ss27_uv"],
                                  cal["target_ss_uv"], ["ss105", "ssm40"])
    # tt room-cal too (cal tt27 -> tt105/ttm40): realistic production trim
    out["tt_roomcal"] = mc_family("tt_roomcal", "tt27", calx["lsb_tt27_uv"],
                                  calx["target_tt_uv"], ["tt105", "ttm40"])
    save("results_phase4_trim.json", out)
    return out

# ---------------- custom core decks (phase2/3) ----------------
CORN = R.CORN
def hdr(name, corner, fnoicor=False):
    lib, reslib, temp, vdd = CORN[corner]
    s = f"{name}\n.include {PDK}/design.ngspice\n.lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {reslib}\n"
    if fnoicor:
        s += ".param fnoicor=1\n"
    s += f".options temp={temp}\n"
    return s, vdd

def core_sub(sizes=None):
    """Base PMOS-input FC core, NCASC bulk=vss, no chop/trim. sizes dict overrides."""
    z = dict(tail_m=24, tail_l=1.0, in_m=8, in_l=2.0, fold_m=8, fold_l=6.0,
             ncasc_m=6, ncasc_l=3.0, pmir_m=6, pmir_l=2.0, pcas_m=8, pcas_l=2.0)
    if sizes:
        z.update(sizes)
    return f""".subckt ota_core inp inn out vdd vss pb_tail pb_fold nb_cascn
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l={z['tail_l']}u m={z['tail_m']} par={z['tail_m']}
Xmp1 nd1a inp nt nt pfet_03v3 w=10u l={z['in_l']}u m={z['in_m']} par={z['in_m']}
Xmp2 nd2a inn nt nt pfet_03v3 w=10u l={z['in_l']}u m={z['in_m']} par={z['in_m']}
Xmnf1 nd1a pb_fold vss vss nfet_03v3 w=10u l={z['fold_l']}u m={z['fold_m']} par={z['fold_m']}
Xmnf2 nd2a pb_fold vss vss nfet_03v3 w=10u l={z['fold_l']}u m={z['fold_m']} par={z['fold_m']}
Xmnc1 na nb_cascn nd1a vss nfet_03v3 w=10u l={z['ncasc_l']}u m={z['ncasc_m']} par={z['ncasc_m']}
Xmnc2 out nb_cascn nd2a vss nfet_03v3 w=10u l={z['ncasc_l']}u m={z['ncasc_m']} par={z['ncasc_m']}
Xmpref nb nb vdd vdd pfet_03v3 w=10u l={z['pmir_l']}u m={z['pmir_m']} par={z['pmir_m']}
Xmpout no nb vdd vdd pfet_03v3 w=10u l={z['pmir_l']}u m={z['pmir_m']} par={z['pmir_m']}
Xmpc1 na na nb nb pfet_03v3 w=10u l={z['pcas_l']}u m={z['pcas_m']} par={z['pcas_m']}
Xmpc2 out na no no pfet_03v3 w=10u l={z['pcas_l']}u m={z['pcas_m']} par={z['pcas_m']}
.ends ota_core
""", z

def bias_base(diode_m=3, ipb_u=9.0, inb_u=11.5, fold_diode_m=2):
    return f"""Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=1u m={diode_m} par={diode_m}
Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold 0 0 nfet_03v3 w=10u l=6u m={fold_diode_m} par={fold_diode_m}
Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnb nb_cascn nxb 90k
Cnb nb_cascn 0 10p
Ipb pb_tail 0 {ipb_u}u
Ipb2 pb_bias 0 6.0u
Inb 0 pb_fold {inb_u}u
"""

NMOS_SUB = """.subckt ota_nmos inp inn out vdd vss pb_tailn pb_foldp pb_cascp
Xmtail nt pb_tailn vss vss nfet_03v3 w=10u l=1u m=24 par=24
Xmn1 nd1a inp nt vss nfet_03v3 w=10u l=2u m=8 par=8
Xmn2 nd2a inn nt vss nfet_03v3 w=10u l=2u m=8 par=8
Xmpf1 nd1a pb_foldp vdd vdd pfet_03v3 w=10u l=6u m=8 par=8
Xmpf2 nd2a pb_foldp vdd vdd pfet_03v3 w=10u l=6u m=8 par=8
Xmpc1 na pb_cascp nd1a vdd pfet_03v3 w=10u l=3u m=6 par=6
Xmpc2 out pb_cascp nd2a vdd pfet_03v3 w=10u l=3u m=6 par=6
Xmnref nb nb vss vss nfet_03v3 w=10u l=2u m=6 par=6
Xmnout no nb vss vss nfet_03v3 w=10u l=2u m=6 par=6
Xmncc1 na na nb vss nfet_03v3 w=10u l=2u m=8 par=8
Xmncc2 out na no vss nfet_03v3 w=10u l=2u m=8 par=8
.ends ota_nmos
"""
BIAS_NMOS = """Xmbnr2 pb_tailn pb_tailn 0 0 nfet_03v3 w=10u l=1u m=3 par=3
Xmbbiasn nb_biasn nb_biasn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xmbpr2 pb_foldp pb_foldp vdd vdd pfet_03v3 w=10u l=6u m=2 par=2
Xsrcpb pb_cascp nb_biasn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xdpb nxp nxp vdd vdd pfet_03v3 w=10u l=8u m=1 par=1
Rpb pb_cascp nxp 90k
Cpb pb_cascp 0 10p
Ipb vdd pb_tailn 9.0u
Ipb2 vdd nb_biasn 6.0u
Inb pb_foldp 0 11.5u
"""
COMP_SUB = """.subckt ota_comp inp inn out vdd vss pb_tail pb_fold nb_cascn pb_tailn
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=1u m=24 par=24
Xmp1 nd1a inp nt nt pfet_03v3 w=10u l=2u m=8 par=8
Xmp2 nd2a inn nt nt pfet_03v3 w=10u l=2u m=8 par=8
Xmtailn ntn pb_tailn vss vss nfet_03v3 w=10u l=1u m=24 par=24
Xmn1 na inp ntn vss nfet_03v3 w=10u l=2u m=8 par=8
Xmn2 no inn ntn vss nfet_03v3 w=10u l=2u m=8 par=8
Xmnf1 nd1a pb_fold vss vss nfet_03v3 w=10u l=6u m=8 par=8
Xmnf2 nd2a pb_fold vss vss nfet_03v3 w=10u l=6u m=8 par=8
Xmnc1 na nb_cascn nd1a vss nfet_03v3 w=10u l=3u m=6 par=6
Xmnc2 out nb_cascn nd2a vss nfet_03v3 w=10u l=3u m=6 par=6
Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6
Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6
Xmpc1 na na nb nb pfet_03v3 w=10u l=2u m=8 par=8
Xmpc2 out na no no pfet_03v3 w=10u l=2u m=8 par=8
.ends ota_comp
"""
BIAS_COMP_EXTRA = """Xmbnr2 pb_tailn pb_tailn 0 0 nfet_03v3 w=10u l=1u m=3 par=3
Ipbn vdd pb_tailn 9.0u
"""

def custom_run(sub, decks):
    """decks: dict name->text. Writes decks/logs/raw under M43/sub, runs parallel."""
    d = M43 / sub
    for s in ("decks", "logs", "raw"):
        (d / s).mkdir(parents=True, exist_ok=True)
    for n, t in decks.items():
        (d / "decks" / f"{n}.spice").write_text(t)
    ng = shutil.which("ngspice") or str(pathlib.Path.home() / "workspace/tools/ngspice/bin/ngspice")
    def one(n):
        t0 = time.time()
        try:
            r = subprocess.run([ng, "-b", str(d / "decks" / f"{n}.spice")],
                               capture_output=True, text=True, timeout=600)
            (d / "logs" / f"{n}.log").write_text(r.stdout + r.stderr)
            return n, r.returncode, round(time.time() - t0, 1)
        except subprocess.TimeoutExpired:
            return n, -99, round(time.time() - t0, 1)
    with concurrent.futures.ThreadPoolExecutor(6) as e:
        out = list(e.map(one, list(decks)))
    print(sub, out, flush=True)
    return d, [(n, rc) for n, rc, _ in out if rc != 0]

def logv(d, name):
    txt = (d / "logs" / f"{name}.log").read_text(errors="ignore")
    return {k: float(v) for k, v in re.findall(r"^(\S+)\s*=\s*([-+0-9.eE]+)\s*$", txt, flags=re.M)}

def ac_from_raw(path, vin="v(inp)"):
    dd = R.parse_raw(path)
    f = dd["frequency"].real; H = dd["v(out)"] / dd[vin]; A = H / (1 - H)
    gain = 20 * math.log10(abs(A[0])); ugb = pm = None
    for i in range(len(f) - 1):
        if abs(A[i]) >= 1 >= abs(A[i + 1]):
            lf = math.log10(f[i]) + (math.log10(f[i + 1]) - math.log10(f[i])) * \
                 math.log10(abs(A[i])) / (math.log10(abs(A[i])) - math.log10(abs(A[i + 1])))
            ugb = 10 ** lf
            ph = [np.angle(A[j], deg=True) for j in (i, i + 1)]
            ph = [x - 360 if x > 0 else x for x in ph]
            frac = (lf - math.log10(f[i])) / (math.log10(f[i + 1]) - math.log10(f[i]))
            pm = 180 + ph[0] + frac * (ph[1] - ph[0])
            break
    return dict(gain_dB=round(gain, 2), ugb_MHz=round(ugb / 1e6, 3) if ugb else None,
                pm_deg=round(pm, 1) if pm is not None else None,
                gain_500Hz_dB=round(20 * math.log10(abs(A[np.argmin(abs(f - 500))])), 2))

def margins_from(v, devs, prefix="m.xota."):
    marg, gm, ids = {}, {}, {}
    for d in devs:
        g = lambda q, d=d: v[f"@{prefix}{d}.m0[{q}]"]
        marg[d] = round((abs(g("vds")) - abs(g("vgs") - g("vth"))) * 1000, 1)
        gm[d] = round(g("gm") * 1e6, 1); ids[d] = round(g("id") * 1e6, 2)
    return marg, gm, ids

DEV_CORE = ["xmtail", "xmp1", "xmp2", "xmnf1", "xmnf2", "xmnc1", "xmnc2",
            "xmpref", "xmpout", "xmpc1", "xmpc2"]
DEV_NMOS = ["xmtail", "xmn1", "xmn2", "xmpf1", "xmpf2", "xmpc1", "xmpc2",
            "xmnref", "xmnout", "xmncc1", "xmncc2"]
DEV_COMP = DEV_CORE + ["xmtailn", "xmn1", "xmn2"]

def cm_deck(name, variant, cm, corner="ss105", kind="opac"):
    h, vdd = hdr(name, corner, fnoicor=(kind == "noise"))
    if variant == "base":
        sub, _ = core_sub(); bias = bias_base()
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_core"
        devs = DEV_CORE; nodes = "v(pb_tail) v(pb_fold) v(nb_cascn) v(nxb) v(xota.nt) v(xota.nd1a) v(xota.nd2a) v(xota.na) v(xota.nb) v(xota.no)"
    elif variant == "nmos":
        sub, bias = NMOS_SUB, BIAS_NMOS
        ota = "Xota inp out out vdd 0 pb_tailn pb_foldp pb_cascp ota_nmos"
        devs = DEV_NMOS; nodes = "v(pb_tailn) v(pb_foldp) v(pb_cascp) v(nb_biasn) v(nxp) v(xota.nt) v(xota.nd1a) v(xota.nd2a) v(xota.na) v(xota.nb) v(xota.no)"
    elif variant == "comp":
        sub, bias = COMP_SUB, bias_base() + BIAS_COMP_EXTRA
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn pb_tailn ota_comp"
        devs = DEV_COMP; nodes = "v(pb_tail) v(pb_fold) v(nb_cascn) v(pb_tailn) v(nxb) v(xota.nt) v(xota.ntn) v(xota.nd1a) v(xota.nd2a) v(xota.na) v(xota.nb) v(xota.no)"
    elif variant == "levelshift":
        sub, _ = core_sub(); bias = bias_base()
        ota = """Xsf1 vdd inp g1s 0 nfet_03v3 w=10u l=1u m=2 par=2
Isf1 g1s 0 20u
Xsf2 vdd out g2s 0 nfet_03v3 w=10u l=1u m=2 par=2
Isf2 g2s 0 20u
Xota g1s g2s out vdd 0 pb_tail pb_fold nb_cascn ota_core"""
        devs = DEV_CORE; nodes = "v(pb_tail) v(pb_fold) v(nb_cascn) v(nxb) v(g1s) v(g2s) v(xota.nt) v(xota.nd1a) v(xota.nd2a) v(xota.na) v(xota.nb) v(xota.no)"
    prints = "\n".join("print " + " ".join(f"@m.xota.{d}.m0[{q}]" for q in ("id", "vgs", "vds", "vth", "gm"))
                       for d in devs)
    if variant == "levelshift":
        prints += "\n" + "\n".join("print " + " ".join(f"@m.{d}.m0[{q}]" for q in ("id", "vgs", "vds", "vth", "gm"))
                                   for d in ("xsf1", "xsf2"))
    if kind == "noise":
        ana = ".noise v(out) Vin dec 20 10 100meg"
        wr = f"setplot noise1\nwrite {M43}/cm205/raw/{name}.raw onoise_spectrum inoise_spectrum"
    else:
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M43}/cm205/raw/{name}.raw v(out) v(inp)"
    t = h + sub + f"Vdd vdd 0 {vdd}\n" + bias + f"""Vin inp 0 DC {cm} AC 1
{ota}
Cl out 0 3p
{ana}
.control
op
print i(vdd) v(out) v(inp) {nodes}
{prints}
run
set filetype=ascii
{wr}
.endc
.end
"""
    return t, devs

def slew_deck_cm(name, variant, d, opname, corner="ss105"):
    """Core follower step 1.25->2.05, .ic from OP log nodes (CM2.05 OP; bias nodes
    approx, out/gates overridden to 1.25)."""
    v = logv(d, opname)
    h, vdd = hdr(name, corner)
    if variant == "nmos":
        sub, bias = NMOS_SUB, BIAS_NMOS
        ota = "Xota inp out out vdd 0 pb_tailn pb_foldp pb_cascp ota_nmos"
    elif variant == "levelshift":
        sub, _ = core_sub(); bias = bias_base()
        ota = """Xsf1 vdd inp g1s 0 nfet_03v3 w=10u l=1u m=2 par=2
Isf1 g1s 0 20u
Xsf2 vdd out g2s 0 nfet_03v3 w=10u l=1u m=2 par=2
Isf2 g2s 0 20u
Xota g1s g2s out vdd 0 pb_tail pb_fold nb_cascn ota_core"""
    elif variant == "comp":
        sub, bias = COMP_SUB, bias_base() + BIAS_COMP_EXTRA
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn pb_tailn ota_comp"
    else:
        sub, _ = core_sub(); bias = bias_base()
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_core"
    ic = []
    for k, val in v.items():
        if k.startswith("v(") and k not in ("v(out)", "v(inp)"):
            ic.append(f"{k}={val:.6f}")
    t = h + sub + f"Vdd vdd 0 {vdd}\n" + bias + f"""Vin inp 0 PWL(0 1.25 2u 1.25 2.002u 2.05 6u 2.05)
{ota}
Cl out 0 3p
.ic {' '.join(ic)} v(out)=1.25
.tran 0.2n 6u 0 0.2n uic
.control
run
set filetype=ascii
write {M43}/cm205/raw/{name}.raw i(vdd) v(out) v(inp)
.endc
.end
"""
    return t

def slew_parse_cm(path, target=2.05, t0=2.002e-6, step=0.8):
    dd = R.parse_raw(path); t, v = dd["time"], dd["v(out)"]
    def settle(tol):
        m = (t >= t0) & (t < 6e-6); bt = t[m][np.abs(v[m] - target) > tol]
        return round(float((bt.max() - t0) * 1e9), 1) if len(bt) else 0.0
    return dict(settle_1pct_ns=settle(0.01 * step), settle_01pct_ns=settle(0.001 * step),
                err_0p5us_mV=round(float(np.interp(t0 + 0.5e-6, t, v) - target) * 1000, 3),
                err_1us_mV=round(float(np.interp(t0 + 1e-6, t, v) - target) * 1000, 3),
                err_3p5us_mV=round(float(np.interp(t0 + 3.5e-6, t, v) - target) * 1000, 3),
                overshoot_mV=round(float(np.max(v[t > t0]) - target) * 1000, 2))

def noise_psd_at(path, freqs=(100, 1000, 10000, 409600, 1e6)):
    dd = R.parse_raw(path); fx = dd["frequency"].real
    psd = np.abs(dd["inoise_spectrum"]) ** 2
    out = {}
    for fq in freqs:
        s = float(np.exp(np.interp(math.log(fq), np.log(fx), np.log(np.maximum(psd, 1e-30)))))
        out[f"{fq:g}Hz_nVrtHz"] = round(math.sqrt(s) * 1e9, 2)
    return out

def phase2():
    decks, meta = {}, {}
    cases = [("base", 1.65), ("base", 2.05), ("nmos", 1.25), ("nmos", 1.65), ("nmos", 2.05),
             ("comp", 1.65), ("comp", 2.05), ("levelshift", 2.05), ("levelshift", 1.65)]
    for var, cm in cases:
        n = f"{var}_ss105_cm{cm}"
        decks[n], devs = cm_deck(n, var, cm)
        meta[n] = (var, cm, devs)
    for var in ("base", "nmos", "levelshift"):
        n = f"{var}_ss105_cm2.05_noise"
        decks[n], devs = cm_deck(n, var, 2.05, kind="noise")
        meta[n] = (var, 2.05, devs)
    d, bad = custom_run("cm205", decks)
    out = dict(bad=bad, cases={})
    for n, (var, cm, devs) in meta.items():
        v = logv(d, n)
        marg, gm, ids = margins_from(v, devs)
        row = dict(variant=var, cm_V=cm, idd_mA=round(-v["i(vdd)"] * 1000, 4),
                   vout=round(v["v(out)"], 4), vos_mV=round((v["v(inp)"] - v["v(out)"]) * 1000, 3),
                   margins_mV=marg, min_margin_mV=min(marg.values()),
                   min_dev=min(marg, key=marg.get), gm_uS=gm, id_uA=ids,
                   nodes={k: round(val, 4) for k, val in v.items() if k.startswith("v(")})
        if n.endswith("_noise"):
            row["inoise_psd"] = noise_psd_at(d / "raw" / f"{n}.raw")
        else:
            row["ac"] = ac_from_raw(d / "raw" / f"{n}.raw")
        if var == "levelshift":
            sm, sgm, sid = margins_from(v, ["xsf1", "xsf2"], prefix="m.")
            row["sf"] = dict(margins_mV=sm, gm_uS=sgm, id_uA=sid,
                             shift_V=round(v["v(inp)"] - v["v(g1s)"], 4),
                             ota_cm_V=round(v["v(g1s)"], 4))
        out["cases"][n] = row
        print(n, "vos_mV", row["vos_mV"], "minmarg", row["min_margin_mV"], row["min_dev"],
              row.get("ac"), row.get("inoise_psd", ""), flush=True)
    # slew decks (need OP logs first)
    sdecks = {}
    for var in ("base", "nmos", "comp", "levelshift"):
        n = f"slew_{var}_ss105_125to205"
        sdecks[n] = slew_deck_cm(n, var, d, f"{var}_ss105_cm2.05")
    d, bad2 = custom_run("cm205", sdecks)
    out["bad"] += bad2
    out["slew"] = {n: slew_parse_cm(d / "raw" / f"{n}.raw") for n in sdecks}
    print("SLEW", json.dumps(out["slew"], indent=1), flush=True)
    save("results_phase2_cm205.json", out)
    return out

# ---------------- Phase 3: PGA ----------------
def fold_estimate(noise_raw, ac_raw, beta=1/9, lpf_fc_list=(None, 100e3, 50e3, 20e3, 10e3, 5e3, 2e3)):
    FCHOP = 1 / 2.441406e-6; FS = 819200.0
    def ill(fx, y, f):
        return np.exp(np.interp(np.log(np.maximum(f, fx[0])), np.log(fx), np.log(np.maximum(y, 1e-30))))
    dn = R.parse_raw(noise_raw); fx = dn["frequency"].real
    psd = np.abs(dn["inoise_spectrum"]) ** 2
    da = R.parse_raw(ac_raw); fa = da["frequency"].real
    H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, math.log10(60e6), 20000)]))
    Sch = np.zeros_like(f)
    for n in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * n * n)
        Sch += w * ill(fx, psd, np.abs(f - n * FCHOP)) + w * ill(fx, psd, f + n * FCHOP)
    Ar = np.interp(np.log(f), np.log(fa), A.real); Ai = np.interp(np.log(f), np.log(fa), A.imag)
    Ac = Ar + 1j * Ai; Hc = Ac / (1 + beta * Ac); H0 = abs(Hc[0])
    s100 = float(ill(fx, psd, np.array([100.0]))[0]); s100k = float(ill(fx, psd, np.array([1e5]))[0])
    K = (s100 - s100k) / (1 / 100 - 1 / 1e5); Sth = s100k - K / 1e5
    out = dict(beta=beta, psd_100Hz_nV=round(math.sqrt(s100) * 1e9, 2),
               psd_fchop_nV=round(math.sqrt(float(ill(fx, psd, np.array([FCHOP]))[0])) * 1e9, 2),
               Sth_nV=round(math.sqrt(max(Sth, 0)) * 1e9, 2),
               flicker_corner_kHz=round(K / Sth / 1e3, 1) if Sth > 0 else None, lpf={})
    fb = np.linspace(10, 500, 491)
    for fc in lpf_fc_list:
        Hlpf2 = np.ones_like(f) if fc is None else 1.0 / (1.0 + (f / fc) ** 2)
        Scont = Sch * np.abs(Hc) ** 2 * Hlpf2
        m = (f >= 10) & (f <= 500)
        cont = float(math.sqrt(np.trapz(Scont[m], f[m])) / H0 * 1e6)
        Ss = np.zeros_like(fb); Sa = np.zeros_like(fb)
        for k in range(80):
            for fk in ([fb + k * FS] if k == 0 else [fb + k * FS, np.abs(fb - k * FS)]):
                Ss += ill(f, Scont, np.maximum(fk, 1.0))
                Sa += ill(f, Scont, np.maximum(fk, 1.0)) * np.abs(np.sinc(fk * 534e-9)) ** 2
        samp = float(math.sqrt(np.trapz(Ss, fb)) / H0 * 1e6)
        aper = float(math.sqrt(np.trapz(Sa, fb)) / H0 * 1e6)
        lab = "none" if fc is None else f"{fc/1e3:g}kHz"
        out["lpf"][lab] = dict(
            cont_uV=round(cont, 4), sampled_instant_uV=round(samp, 4),
            sampled_aperture534_uV=round(aper, 4),
            SNDR20_sampled_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (samp * 1e-6)), 2),
            SNDR20_cont_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (cont * 1e-6)), 2))
    return out

PGA_VARIANTS = {
    # name: sizes, bias(diode_m,ipb,inb,fold_diode_m), note
    "pga0_Icore": (dict(), (3, 9.0, 11.5, 2), "I core as-is Itail72"),
    "pga1_in24": (dict(tail_m=48, in_m=24), (6, 9.0, 11.5, 2), "in24/L2 WLx3, Itail72"),
    "pga2_in24_It144": (dict(tail_m=48, in_m=24, fold_m=16, ncasc_m=12, pmir_m=12, pcas_m=16),
                        (6, 18.0, 11.75, 2), "in24, Itail144, branch22"),
    "pga3_in32L3_It144": (dict(tail_m=48, in_m=32, in_l=3.0, fold_m=16, ncasc_m=12, pmir_m=12, pcas_m=16),
                          (6, 18.0, 11.75, 2), "in32/L3 WLx6, Itail144, branch22"),
}

def pga_deck(name, var, corner, kind):
    sizes, (dm, ipb, inb, fdm), note = PGA_VARIANTS[var]
    h, vdd = hdr(name, corner, fnoicor=(kind == "noise"))
    sub, z = core_sub(sizes); bias = bias_base(dm, ipb, inb, fdm)
    if kind == "noise":
        ana = ".noise v(out) Vin dec 20 10 100meg"
        wr = f"setplot noise1\nwrite {M43}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum"
    else:
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M43}/pga/raw/{name}.raw v(out) v(inp)"
    prints = "\n".join("print " + " ".join(f"@m.xota.{d}.m0[{q}]" for q in ("id", "vgs", "vds", "vth", "gm"))
                       for d in DEV_CORE)
    t = h + sub + f"Vdd vdd 0 {vdd}\n" + bias + f"""Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_core
Cl out 0 3p
{ana}
.control
op
print i(vdd) v(out) v(inp) v(pb_tail) v(pb_fold) v(nb_cascn) v(xota.nt) v(xota.nd1a) v(xota.na) v(xota.nb) v(xota.no)
{prints}
run
set filetype=ascii
{wr}
.endc
.end
"""
    return t, z

def pga_res_deck(name, var, r1, corner="ss105", kind="ac"):
    sizes, (dm, ipb, inb, fdm), note = PGA_VARIANTS[var]
    h, vdd = hdr(name, corner, fnoicor=(kind == "noise"))
    sub, z = core_sub(sizes); bias = bias_base(dm, ipb, inb, fdm)
    if kind == "noise":
        ana = ".noise v(out) Vin dec 20 10 100meg"
        wr = f"setplot noise1\nwrite {M43}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum"
    else:
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M43}/pga/raw/{name}.raw v(out) v(vin) v(inn)"
    t = h + sub + f"Vdd vdd 0 {vdd}\n" + bias + f"""Vcm inp 0 1.65
Vin vin 0 DC 1.65 AC 1
R1 vin inn {r1}
Rf out inn {8*r1}
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_core
Cl out 0 3p
{ana}
.control
op
print i(vdd) v(out) v(inn)
run
set filetype=ascii
{wr}
.endc
.end
"""
    return t

def phase3():
    decks, meta = {}, {}
    for var in PGA_VARIANTS:
        for kind in ("ac", "noise"):
            n = f"{var}_ss105_{kind}"
            decks[n], z = pga_deck(n, var, "ss105", kind)
            meta[n] = (var, "ss105", kind, z)
    for kind in ("ac", "noise"):
        n = f"pga2_in24_It144_tt27_{kind}"
        decks[n], z = pga_deck(n, "pga2_in24_It144", "tt27", kind)
        meta[n] = ("pga2_in24_It144", "tt27", kind, z)
    for r1 in (5000, 20000):
        for kind in ("ac", "noise"):
            n = f"pgares_r1_{r1//1000}k_ss105_{kind}"
            decks[n] = pga_res_deck(n, "pga2_in24_It144", r1, kind=kind)
            meta[n] = (f"pgares_r1_{r1//1000}k", "ss105", kind, None)
    d, bad = custom_run("pga", decks)
    out = dict(bad=bad, variants={})
    for var, (sizes, bias, note) in PGA_VARIANTS.items():
        for corner in (["ss105", "tt27"] if var == "pga2_in24_It144" else ["ss105"]):
            n = f"{var}_{corner}_ac"
            v = logv(d, n)
            marg, gm, ids = margins_from(v, DEV_CORE)
            _, z = core_sub(sizes)
            area = (10 * z["tail_l"] * z["tail_m"] + 2 * 10 * z["in_l"] * z["in_m"]
                    + 2 * 10 * z["fold_l"] * z["fold_m"] + 2 * 10 * z["ncasc_l"] * z["ncasc_m"]
                    + 2 * 10 * z["pmir_l"] * z["pmir_m"] + 2 * 10 * z["pcas_l"] * z["pcas_m"]
                    + 10 * bias[0] + 20 + 10 * 6 * bias[3] + 20 + 80)
            row = dict(note=note, corner=corner, sizes=z, bias=bias, area_gate_bias_um2=area,
                       idd_mA=round(-v["i(vdd)"] * 1000, 4),
                       power_mW=round(-v["i(vdd)"] * CORN[corner][3] * 1000, 4),
                       margins_mV=marg, min_margin_mV=min(marg.values()),
                       min_dev=min(marg, key=marg.get), gm_uS=gm, id_uA=ids,
                       ac=ac_from_raw(d / "raw" / f"{n}.raw"),
                       fold_beta1_9=fold_estimate(d / "raw" / f"{var}_{corner}_noise.raw",
                                                  d / "raw" / f"{n}.raw", beta=1/9),
                       fold_beta0p5=fold_estimate(d / "raw" / f"{var}_{corner}_noise.raw",
                                                  d / "raw" / f"{n}.raw", beta=0.5,
                                                  lpf_fc_list=(None,)))
            out["variants"][f"{var}_{corner}"] = row
            print(var, corner, "idd", row["idd_mA"], "ac", row["ac"],
                  "Sth", row["fold_beta1_9"]["Sth_nV"], "psdfchop", row["fold_beta1_9"]["psd_fchop_nV"],
                  {k: (x["sampled_instant_uV"], x["SNDR20_sampled_dB"])
                   for k, x in row["fold_beta1_9"]["lpf"].items()}, flush=True)
    out["resistive_pga"] = {}
    for r1 in (5000, 20000):
        n = f"pgares_r1_{r1//1000}k_ss105_ac"
        dd = R.parse_raw(d / "raw" / f"{n}.raw")
        f = dd["frequency"].real; G = dd["v(out)"] / dd["v(vin)"]
        g0 = abs(G[np.argmin(abs(f - 100))])
        bw = None
        for i in range(len(f) - 1):
            if abs(G[i]) >= g0 / math.sqrt(2) >= abs(G[i + 1]):
                bw = float(f[i]); break
        v = logv(d, n)
        out["resistive_pga"][f"r1_{r1//1000}k"] = dict(
            r1_ohm=r1, rf_ohm=8 * r1, gain_100Hz=round(float(g0), 3),
            gain_100Hz_dB=round(20 * math.log10(g0), 2), bw_3dB_Hz=bw,
            idd_mA=round(-v["i(vdd)"] * 1000, 4), vout=round(v["v(out)"], 4),
            inoise_psd_unchopped=noise_psd_at(d / "raw" / f"pgares_r1_{r1//1000}k_ss105_noise.raw"))
        print("RESPGA", r1, out["resistive_pga"][f"r1_{r1//1000}k"], flush=True)
    # arithmetic budgets
    T = 378.15; kB = 1.380649e-23
    out["budget_arithmetic"] = dict(
        req_total_uV_20mV_85dB=round(0.020 / math.sqrt(2) / 10 ** (85 / 20) * 1e6, 4),
        req_psd_flat_nV_for_cont_only=round(0.020 / math.sqrt(2) / 10 ** (85 / 20) / math.sqrt(490) * 1e9, 2),
        req_psd_flat_nV_half_variance=round(0.020 / math.sqrt(2) / 10 ** (85 / 20) / math.sqrt(2) / math.sqrt(490) * 1e9, 2),
        r1_noise_nV={f"{r1//1000}k": round(math.sqrt(4 * kB * T * r1) * 1e9, 2) for r1 in (2000, 5000, 20000)},
        ktc_sc_uV_per_sample={f"Cs{cs}p": round(math.sqrt(kB * T / (cs * 1e-12)) * 1e6, 2) for cs in (2, 8, 16, 32)},
        ktc_sc_inband_uV_osr819={f"Cs{cs}p": round(math.sqrt(kB * T / (cs * 1e-12)) / math.sqrt(819.2) * 1e6, 4) for cs in (2, 8, 16, 32)},
        lpf_tau_us={f"{fc//1000}kHz": round(1 / (2 * math.pi * fc) * 1e6, 2) for fc in (2000, 5000, 10000, 20000)},
        lpf_settle01pct_us={f"{fc//1000}kHz": round(math.log(1000) / (2 * math.pi * fc) * 1e6, 1) for fc in (2000, 5000, 10000, 20000)},
        lpf_atten_fchop_dB={f"{fc//1000}kHz": round(-10 * math.log10(1 + (409600 / fc) ** 2), 1) for fc in (2000, 5000, 10000, 20000, 50000, 100000)})
    save("results_phase3_pga.json", out)
    return out

# ---- phase2b/3b bounded follow-ups ----
def phase2b():
    decks, meta = {}, {}
    # base/nmos noise at CM1.65 fair PSD; nmos cold CM2.05; nmos pcasc-resize
    for var, cm, corner in (("base",1.65,"ss105"),("nmos",1.65,"ss105"),("nmos",2.05,"ssm40")):
        n = f"{var}_{corner}_cm{cm}_noise" if corner=="ss105" else f"{var}_{corner}_cm{cm}"
        kind = "noise" if corner=="ss105" else "opac"
        decks[n], devs = cm_deck(n, var, cm, corner=corner, kind=kind)
        meta[n] = (var, cm, devs, corner)
    # nmos with pcasc m12/L2 (output headroom) + fold m12/L6
    sub_big = NMOS_SUB.replace("Xmpc1 na pb_cascp nd1a vdd pfet_03v3 w=10u l=3u m=6 par=6",
                               "Xmpc1 na pb_cascp nd1a vdd pfet_03v3 w=10u l=2u m=12 par=12") \
                      .replace("Xmpc2 out pb_cascp nd2a vdd pfet_03v3 w=10u l=3u m=6 par=6",
                               "Xmpc2 out pb_cascp nd2a vdd pfet_03v3 w=10u l=2u m=12 par=12") \
                      .replace("l=6u m=8 par=8\nXmpf2", "l=6u m=12 par=12\nXmpf2") \
                      .replace("Xmpf2 nd2a pb_foldp vdd vdd pfet_03v3 w=10u l=6u m=8 par=8",
                               "Xmpf2 nd2a pb_foldp vdd vdd pfet_03v3 w=10u l=6u m=12 par=12")
    # fold bias diode m2 inb11.5 -> fold12 current 69u too high; scale inb to 7.67 for 46u
    bias_big = BIAS_NMOS.replace("Inb pb_foldp 0 11.5u", "Inb pb_foldp 0 7.667u")
    for cm, corner in ((2.05,"ss105"),(1.65,"ss105"),(2.05,"ssm40")):
        n = f"nmosbig_{corner}_cm{cm}"
        h, vdd = hdr(n, corner)
        prints = "\n".join("print " + " ".join(f"@m.xota.{d}.m0[{q}]" for q in ("id","vgs","vds","vth","gm")) for d in DEV_NMOS)
        decks[n] = h + sub_big + f"Vdd vdd 0 {vdd}\n" + bias_big + f"""Vin inp 0 DC {cm} AC 1
Xota inp out out vdd 0 pb_tailn pb_foldp pb_cascp ota_nmos
Cl out 0 3p
.ac dec 50 10 500meg
.control
op
print i(vdd) v(out) v(inp) v(pb_tailn) v(pb_foldp) v(pb_cascp) v(xota.nt) v(xota.nd1a) v(xota.na) v(xota.nb) v(xota.no)
{prints}
run
set filetype=ascii
write {M43}/cm205/raw/{n}.raw v(out) v(inp)
.endc
.end
"""
        meta[n] = ("nmosbig_pcasc12L2_fold12", cm, DEV_NMOS, corner)
    d, bad = custom_run("cm205", decks)
    out = dict(bad=bad, cases={})
    for n, (var, cm, devs, corner) in meta.items():
        v = logv(d, n); marg, gm, ids = margins_from(v, devs)
        row = dict(variant=var, cm_V=cm, corner=corner, idd_mA=round(-v["i(vdd)"]*1000,4),
                   vout=round(v["v(out)"],4), vos_mV=round((v["v(inp)"]-v["v(out)"])*1000,3),
                   margins_mV=marg, min_margin_mV=min(marg.values()), min_dev=min(marg,key=marg.get),
                   gm_uS=gm, id_uA=ids,
                   nodes={k: round(val,4) for k,val in v.items() if k.startswith("v(")})
        if n.endswith("_noise"):
            row["inoise_psd"] = noise_psd_at(d/"raw"/f"{n}.raw")
        else:
            row["ac"] = ac_from_raw(d/"raw"/f"{n}.raw")
        out["cases"][n] = row
        print(n, row["vos_mV"], row["min_margin_mV"], row["min_dev"], row.get("ac"), row.get("inoise_psd",""), flush=True)
    save("results_phase2b_cm205.json", out)
    return out

def phase3b():
    """Cap-feedback PGA direct AC/noise (pga2 core) + integrated-PSD PGA estimate."""
    decks = {}
    for cs, cf in ((8,1),(16,2)):
        for kind in ("ac","noise"):
            n = f"pgacap_cs{cs}p_cf{cf}p_ss105_{kind}"
            sizes, (dm, ipb, inb, fdm), note = PGA_VARIANTS["pga2_in24_It144"]
            h, vdd = hdr(n, "ss105", fnoicor=(kind=="noise"))
            sub, z = core_sub(sizes); bias = bias_base(dm, ipb, inb, fdm)
            if kind == "noise":
                ana = ".noise v(out) Vin dec 20 10 100meg"
                wr = f"setplot noise1\nwrite {M43}/pga/raw/{n}.raw onoise_spectrum inoise_spectrum"
            else:
                ana = ".ac dec 50 10 500meg"
                wr = f"write {M43}/pga/raw/{n}.raw v(out) v(vin) v(inn)"
            decks[n] = h + sub + f"Vdd vdd 0 {vdd}\n" + bias + f"""Vcm inp 0 1.65
Vin vin 0 DC 1.65 AC 1
Cs vin inn {cs}p
Cf out inn {cf}p
Rdc out inn 100meg
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_core
Cl out 0 3p
{ana}
.control
op
print i(vdd) v(out) v(inn)
run
set filetype=ascii
{wr}
.endc
.end
"""
    d, bad = custom_run("pga", decks)
    out = dict(bad=bad, cap_pga={})
    for cs, cf in ((8,1),(16,2)):
        n = f"pgacap_cs{cs}p_cf{cf}p_ss105_ac"
        dd = R.parse_raw(d/"raw"/f"{n}.raw"); f = dd["frequency"].real
        G = dd["v(out)"]/dd["v(vin)"]
        g = {f"{fq}Hz": round(float(abs(G[np.argmin(abs(f-fq))])),3) for fq in (10,100,500,10000,100000)}
        g0 = abs(G[np.argmin(abs(f-100))]); bw = None
        for i in range(len(f)-1):
            if abs(G[i]) >= g0/math.sqrt(2) >= abs(G[i+1]):
                bw = float(f[i]); break
        v = logv(d, n)
        out["cap_pga"][f"cs{cs}p_cf{cf}p"] = dict(gain_by_freq=g, bw_3dB_Hz=bw,
            idd_mA=round(-v["i(vdd)"]*1000,4), vout=round(v["v(out)"],4),
            inoise_psd_unchopped=noise_psd_at(d/"raw"/f"pgacap_cs{cs}p_cf{cf}p_ss105_noise.raw"))
        print("CAPPGA", cs, cf, out["cap_pga"][f"cs{cs}p_cf{cf}p"], flush=True)
    # integrated deck PSD/A (bulk_vss, chop switches+trim+clamps) as PGA beta1/9
    for corner in ("ss105","tt27","ff105"):
        nr = M43/"bulk_vss"/"raw"/f"noise_{corner}.raw"
        ar = M43/"bulk_vss"/"raw"/f"ac_{corner}.raw"
        if nr.exists() and ar.exists():
            out[f"integrated_Icore_as_pga_{corner}"] = fold_estimate(nr, ar, beta=1/9)
            print("INTPGA", corner, out[f"integrated_Icore_as_pga_{corner}"]["Sth_nV"],
                  {k:(x["sampled_instant_uV"],x["SNDR20_sampled_dB"]) for k,x in out[f"integrated_Icore_as_pga_{corner}"]["lpf"].items()}, flush=True)
    save("results_phase3b_pga.json", out)
    return out

if __name__ == "__main__":
    which = sys.argv[1:] or ["phase1", "phase2", "phase2b", "phase3", "phase3b", "phase4"]
    for w in which:
        print("===", w, flush=True)
        globals()[w]()
    comb = {}
    for fn, key in (("results_phase1_bulk.json", "phase1_bulk"),
                    ("results_phase2_cm205.json", "phase2_cm205"),
                    ("results_phase2b_cm205.json", "phase2b_cm205"),
                    ("results_phase3_pga.json", "phase3_pga"),
                    ("results_phase3b_pga.json", "phase3b_pga"),
                    ("results_phase4_trim.json", "phase4_trim")):
        if (M43 / fn).exists():
            comb[key] = json.loads((M43 / fn).read_text())
    if comb:
        save("results.json", comb)
    print("DONE", which)
