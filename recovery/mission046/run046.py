"""Mission046 Task A: schematic closure from papers.
(1) LPF pick: RC LPF fc50k R/C trade (100k/31.8p .. 800k/3.975p) tran corners
    ss105/ffm40 (+tt27 @400k), gain/offset/ripple/sampled-alias-vs-phase,
    ADC sampling-kickback variant, R-noise + area arithmetic. vs SC+Rser (045).
(2) D trim MC rerun on PSRR candidate (in14/L1.1 TGw6 branchw9 ccnd2p+2k,
    Cnb1p, resistor combo_x4w1, Rnb diode-stack): nominal LSB/target, hot-cal
    MC seeds101-111 ss/ff, eval hot+cold, gate screen<=500 & max<=500 uV.
(3) SAR-assisted offset cal: sar_cal.py applied to MC D0 (decisions, agreement
    with direct compute, meas-noise sensitivity analytic MC) + PGA digital
    fine-cal budget arithmetic.
Gates unchanged. Production HOLD. No zip/push (parent)."""
import pathlib, json, math, sys, random, statistics
import numpy as np
B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M46 = B / "mission046_schematic"
sys.path.insert(0, str(B / "mission045_pga")); sys.path.insert(0, str(M46))
import run045 as PGA           # PGA slice (sets M44.M44, R)
sys.path.insert(0, str(B / "mission045_psrr"))
import run045 as PS            # NOTE same module name: this is PGA again if cached
# load PSRR module under distinct name
import importlib.util
spec = importlib.util.spec_from_file_location("run045_psrr", B / "mission045_psrr/run045.py")
PS = importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
R = PGA.R; CORN = PGA.CORN; kB = PGA.kB; T = PGA.T
import sar_cal

def save(name, obj):
    (M46 / name).write_text(json.dumps(obj, indent=1, allow_nan=False)); print("saved", name, flush=True)

# ---------------- (1) LPF R/C trade ----------------
IC = {"dc0": 1.45, "dcp20": 1.29, "dcm20": 1.61}
VINS = (("dc0", "1.45"), ("dcp20", "1.47"), ("dcm20", "1.43"))
LPFS = {"r100k": ("100k", "31.8p", 31.8), "r200k": ("200k", "15.9p", 15.9),
        "r400k": ("400k", "7.95p", 7.95), "r800k": ("800k", "3.975p", 3.975)}

def lpf_deck(name, corner, lab, vin, rlab, kick=False, csamp="2p"):
    r, c, _ = LPFS[rlab]
    t = PGA.base_tran(name, corner, vin)
    extra = f"Rlpf out lpf {r}\nClpf lpf 0 {c}\n"
    if kick:  # ADC sampling cap 2p, TG w4/w8, sample lpf 0.4us then reset to vcm, Fs=819.2k
        vdd = CORN[corner][3]
        extra += (f"Vphs phs 0 PULSE(0 {vdd} 0.35u 5n 5n 0.40u 1.220703u)\n"
                  f"Vphsb phs_b 0 PULSE({vdd} 0 0.35u 5n 5n 0.40u 1.220703u)\n"
                  f"Vphr phr 0 PULSE(0 {vdd} 0.85u 5n 5n 0.30u 1.220703u)\n"
                  f"Vphrb phr_b 0 PULSE({vdd} 0 0.85u 5n 5n 0.30u 1.220703u)\n"
                  "Xksn lpf phs ks 0 nfet_03v3 w=4u l=0.5u m=1 par=1\n"
                  "Xksp lpf phs_b ks vdd pfet_03v3 w=8u l=0.5u m=1 par=1\n"
                  "Xkrn ks phr vcmn 0 nfet_03v3 w=4u l=0.5u m=1 par=1\n"
                  "Xkrp ks phr_b vcmn vdd pfet_03v3 w=8u l=0.5u m=1 par=1\n"
                  "Vvcmn vcmn 0 1.45\nCsamp ks 0 "+csamp+"\n")
    t = t.replace(".tran", extra + ".tran", 1)
    lines=t.splitlines()
    lines=[(l+" v(lpf)"+(" v(ks)" if kick else "")) if l.startswith("write ") else l for l in lines]
    t="\n".join(lines)+"\n"
    t = t.replace(".ic ", f".ic v(lpf)={IC[lab]} " + (f"v(ks)={IC[lab]} " if kick else ""))
    t = t.replace(".tran 1n 48.82812u", ".tran 1n 97.65624u")
    # write raw under mission046/pga
    t = t.replace(str(PGA.M45) + "/pga/raw/", str(M46) + "/pga/raw/")
    return t

def run_pga_decks(decks):
    import shutil, subprocess, time, concurrent.futures
    d = M46 / "pga"
    for s in ("decks", "logs", "raw"): (d / s).mkdir(parents=True, exist_ok=True)
    for n, t in decks.items(): (d / "decks" / f"{n}.spice").write_text(t)
    ng = shutil.which("ngspice")
    def one(n):
        raw = d / "raw" / f"{n}.raw"; log = d / "logs" / f"{n}.log"
        if log.exists() and raw.exists() and raw.stat().st_size > 1000: return n, 0, "cached"
        t0 = time.time()
        try:
            r = subprocess.run([ng, "-b", str(d / "decks" / f"{n}.spice")], capture_output=True, text=True, timeout=1200)
            log.write_text(r.stdout + r.stderr); return n, r.returncode, f"{time.time()-t0:.0f}s"
        except subprocess.TimeoutExpired: return n, -99, "TIMEOUT"
    with concurrent.futures.ThreadPoolExecutor(4) as e: out = list(e.map(one, list(decks)))
    print(out, flush=True)
    return d, [(n, rc) for n, rc, _ in out if rc != 0]

def lpf_stats(d, name):
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); t, v = dd["time"], dd["v(lpf)"]
    t0 = 73.2418e-6  # last 10 chop periods
    m = t >= t0
    # sampled alias: sample at Fs=2*fchop, phase sweep 0..T/2
    ph = []
    for phi_ns in range(0, 1221, 40):
        vals = [np.interp(t0 + k * (T / 2) + phi_ns * 1e-9, t, v) for k in range(16)]
        ph.append(float(np.mean(vals)))
    ph = np.array(ph); mean = float(np.mean(v[m]))
    return dict(mean_out_V=round(mean, 6),
                ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 4),
                sample_phase_dev_uV=dict(min=round(float((ph.min() - mean) * 1e6), 1),
                                         max=round(float((ph.max() - mean) * 1e6), 1),
                                         pp=round(float((ph.max() - ph.min()) * 1e6), 1)),
                idd_mA=round(float(-np.mean(dd["i(vdd)"][m])) * 1000, 4))

def phase_lpf():
    decks = {}
    for rlab in LPFS:
        for c in ("ss105", "ffm40"):
            for lab, vin in VINS:
                n = f"lpf_{rlab}_{c}_{lab}"; decks[n] = lpf_deck(n, c, lab, vin, rlab)
    for lab, vin in VINS:
        n = f"lpf_r400k_tt27_{lab}"; decks[n] = lpf_deck(n, "tt27", lab, vin, "r400k")
    for lab, vin in (("dc0", "1.45"), ("dcp20", "1.47")):
        n = f"lpfkick_r400k_ss105_{lab}"; decks[n] = lpf_deck(n, "ss105", lab, vin, "r400k", kick=True)
        n = f"lpfkick_r100k_ss105_{lab}"; decks[n] = lpf_deck(n, "ss105", lab, vin, "r100k", kick=True)
    d, bad = run_pga_decks(decks)
    out = dict(bad=bad, variants={})
    for rlab in LPFS:
        for c in ("ss105", "ffm40") + (("tt27",) if rlab == "r400k" else ()):
            st = {lab: lpf_stats(d, f"lpf_{rlab}_{c}_{lab}") for lab, _ in VINS}
            out["variants"][f"{rlab}_{c}"] = dict(stats=st, **PGA.gain_off(st["dc0"], st["dcp20"], st["dcm20"]))
            print("LPF", rlab, c, out["variants"][f"{rlab}_{c}"]["gain_avg"],
                  out["variants"][f"{rlab}_{c}"]["offset_out_uV"], st["dcp20"]["ripple_pp_mV"],
                  st["dcp20"]["sample_phase_dev_uV"], flush=True)
    kick = {}
    for rlab in ("r400k", "r100k"):
        st = {lab: lpf_stats(d, f"lpfkick_{rlab}_ss105_{lab}") for lab in ("dc0", "dcp20")}
        base = out["variants"][f"{rlab}_ss105"]["stats"]
        kick[rlab] = dict(stats=st,
            mean_shift_dc0_uV=round((st["dc0"]["mean_out_V"] - base["dc0"]["mean_out_V"]) * 1e6, 1),
            mean_shift_dcp20_uV=round((st["dcp20"]["mean_out_V"] - base["dcp20"]["mean_out_V"]) * 1e6, 1))
        print("KICK", rlab, kick[rlab]["mean_shift_dc0_uV"], kick[rlab]["mean_shift_dcp20_uV"],
              st["dcp20"]["ripple_pp_mV"], flush=True)
    out["adc_kickback_2p_Fs"] = kick
    # R-noise arithmetic: PSD 4kTR/(1+(f/fc)^2), alias Fs=819.2k, band 10-500, in-ref /8
    fc = 1 / (2 * math.pi * 100e3 * 31.8e-12); Fs = 819200.0
    noise = {}
    for rlab, (r, c, cpf) in LPFS.items():
        Rr = float(r[:-1]) * 1e3
        row = {}
        for corner, tempC, base_uV in (("ss105", 105, 0.588), ("tt27", 27, 0.412), ("ffm40", -40, 0.316)):
            Temp = tempC + 273.15; fb = np.linspace(10, 500, 491); Ss = np.zeros_like(fb)
            for k in range(0, 200):
                for fk in ([fb] if k == 0 else [fb + k * Fs, np.abs(k * Fs - fb)]):
                    Ss += 4 * kB * Temp * Rr / (1 + (fk / fc) ** 2)
            rms_in = math.sqrt(np.trapz(Ss, fb)) / 8 * 1e6
            tot = math.sqrt(base_uV ** 2 + rms_in ** 2)
            row[corner] = dict(lpfR_inref_uV=round(rms_in, 4), total_uV=round(tot, 4),
                               SNDR20_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2))
        # area: cap MIM2f/MOS4f est; R ppoly 1k sheet w1 (100k: 350 sheet w1 alt noted), serpentine pitch w+0.6..1.5
        Rr_k = Rr / 1e3; length = Rr_k * 1.0  # 1k ohm/sq, w=1um -> L=Rk um
        row["area_um2"] = dict(cap_MIM2f=round(cpf * 1000 / 2), cap_MOS4f_est=round(cpf * 1000 / 4),
                               R_1ksheet_w1=[round(length * 1.6), round(length * 2.5)],
                               total_MOS_Rmid=round(cpf * 1000 / 4 + length * 2.05),
                               total_MIM_Rmid=round(cpf * 1000 / 2 + length * 2.05))
        noise[rlab] = row; print("LPFNOISE", rlab, row["ss105"], row["area_um2"], flush=True)
    out["noise_area_arith"] = noise
    out["fc_Hz"] = round(fc, 1)
    save("results_lpf.json", out); return out


def phase_kick2():
    decks={}
    for rlab in ("r100k","r400k"):
        for cs in ("0.5p","0.25p"):
            for lab,vin in (("dc0","1.45"),("dcp20","1.47")):
                n=f"lpfkick{cs}_{rlab}_ss105_{lab}"; decks[n]=lpf_deck(n,"ss105",lab,vin,rlab,kick=True,csamp=cs)
    d,bad=run_pga_decks(decks)
    lpf=json.loads((M46/"results_lpf.json").read_text())
    out=dict(bad=bad)
    for rlab in ("r100k","r400k"):
        for cs in ("0.5p","0.25p"):
            st={lab:lpf_stats(d,f"lpfkick{cs}_{rlab}_ss105_{lab}") for lab in ("dc0","dcp20")}
            base=lpf["variants"][f"{rlab}_ss105"]["stats"]
            out[f"{rlab}_cs{cs}"]=dict(stats=st,
                mean_shift_dc0_uV=round((st["dc0"]["mean_out_V"]-base["dc0"]["mean_out_V"])*1e6,1),
                mean_shift_dcp20_uV=round((st["dcp20"]["mean_out_V"]-base["dcp20"]["mean_out_V"])*1e6,1),
                gain_dcp20=round((st["dcp20"]["mean_out_V"]-st["dc0"]["mean_out_V"])/0.020,4))
            print("KICK2",rlab,cs,out[f"{rlab}_cs{cs}"]["mean_shift_dcp20_uV"],out[f"{rlab}_cs{cs}"]["gain_dcp20"],st["dcp20"]["ripple_pp_mV"],flush=True)
    save("results_kick2.json",out); return out

# ---------------- (2) D trim MC on PSRR candidate ----------------
SEEDS = list(range(101, 112))
scale = {"ss": 0.8125, "tt": 0.975341796875, "ff": 1.219482421875}
def bias_mods(corner):
    return [("Cnb nb_cascn 0 10.0p", "Cnb nb_cascn 0 1p"),
      (f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[corner[:2]]:.1f}u r_width=2u",
       f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[corner[:2]]/8:.1f}u r_width=1u"),
      ("Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16",
       "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4"),
      ("XRbias vdd nbias_r vss ppolyf_u_1k r_length=5600u r_width=2u",
       "XRbias vdd nbias_r vss ppolyf_u_1k r_length=700u r_width=1u"),
      ("Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=2 par=2",
       "Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=8 par=8"),
      ("Xmn_tail nt nbias vss vss nfet_03v3 w=5u l=2u m=1 par=1",
       "Xmn_tail nt nbias vss vss nfet_03v3 w=20u l=2u m=1 par=1"),
      ("Rnb nb_cascn nxb 90k", "Xdnb1 nb_cascn nb_cascn nxb vss nfet_03v3 w=10u l=2u m=1 par=1"),
      ("Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1",
       "Xdnb2 nxb nxb 0 0 nfet_03v3 w=10u l=2u m=1 par=1")]

def setup_trim():
    d = M46 / "trim"
    for s in ("decks", "logs", "raw"): (d / s).mkdir(parents=True, exist_ok=True)
    R.M = d
    orig_ota = R.ota_sub; orig_bias = R.bias_and_trim
    def cand_ota():
        t = orig_ota()
        for a, b in PS.both(PS.IN1, PS.IN2, m=14, l=1.1) + PS.sw_mods(6, 9):
            assert a in t, a; t = t.replace(a, b)
        return t
    def cand_bias(corner, code, vdd_src=None, dis_src=None, bias_ramp=False):
        s = orig_bias(corner, code, vdd_src=vdd_src, dis_src=dis_src, bias_ramp=bias_ramp)
        for a, b in bias_mods(corner):
            if a in s: s = s.replace(a, b)  # resistor mods live in header subckt, applied whole-deck
        return s
    R.ota_sub = cand_ota; R.bias_and_trim = cand_bias
    return d

def apply_resistor_mods(path, corner):
    t = path.read_text()
    for a, b in bias_mods(corner):
        if a in t: t = t.replace(a, b)
    path.write_text(t)

def d_deck_cc(name, corner, code, seed=None):
    n = R.d_deck(name, corner, code, seed=seed, gen_ic=R.gen_ic(corner))
    p = R.M / "decks" / f"{n}.spice"; t = p.read_text()
    if "Ccc out" not in t:
        assert "Cl out 0 3p" in t
        t = t.replace("Cl out 0 3p", "Cl out 0 3p\nCcc out ncc 2p\nRcc ncc nd2c 2k", 1)
        p.write_text(t)
    apply_resistor_mods(p, corner)
    return n

def run_trim_decks(names):
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(4) as e:
        out = list(e.map(R.run_one, names))
    print([(n, s) for n, _, s in out], flush=True)
    return [(n, rc) for n, rc, _ in out if rc != 0]

def phase_trim():
    setup_trim()
    opnames=[]
    for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27"):
        n=R.op_deck(c); apply_resistor_mods(R.M/"decks"/f"{n}.spice", c); opnames.append(n)
    bad = run_trim_decks(opnames)
    nom_names = [d_deck_cc(f"d_cand_code0_{c}", c, 0) for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27")]
    nom_names += [d_deck_cc("d_cand_codep16_ss105", "ss105", 16),
                  d_deck_cc("d_cand_codep16_ff105", "ff105", 16),
                  d_deck_cc("d_cand_codem16_ss105", "ss105", -16),
                  d_deck_cc("d_cand_codem16_ff105", "ff105", -16)]
    bad += run_trim_decks(nom_names)
    nom = {n: R.D_of(n) for n in nom_names}
    for n, v in nom.items(): print("NOM", n, v["D_uv"], v["idd_mA"], flush=True)
    lsb = {}
    for fam, hot, cold in (("ss", "ss105", "ssm40"), ("ff", "ff105", "ffm40")):
        lsb[fam] = round((nom[f"d_cand_codep16_{hot}"]["D_uv"] - nom[f"d_cand_codem16_{hot}"]["D_uv"]) / 32, 2)
    target = {fam: round(-(nom[f"d_cand_code0_{cold}"]["D_uv"] - nom[f"d_cand_code0_{hot}"]["D_uv"]) / 2, 1)
              for fam, hot, cold in (("ss", "ss105", "ssm40"), ("ff", "ff105", "ffm40"))}
    print("LSB", lsb, "TARGET", target, flush=True)
    out = dict(bad=bad, nominal=nom, lsb_uV=lsb, target_uV=target, families={})
    for fam, hot, cold in (("ss", "ss105", "ssm40"), ("ff", "ff105", "ffm40")):
        names = [d_deck_cc(f"d_cand_{fam}_code0_s{s}_{hot}", hot, 0, seed=s) for s in SEEDS]
        bad += run_trim_decks(names)
        d0 = {s: R.D_of(f"d_cand_{fam}_code0_s{s}_{hot}")["D_uv"] for s in SEEDS}
        codes, sar = {}, {}
        for s in SEEDS:
            codes[s] = sar_cal.direct_code(d0[s], lsb[fam], target[fam])
            sc, dec = sar_cal.sar_code_model(d0[s], lsb[fam], target[fam])
            sar[s] = dict(sar_code=sc, direct_code=codes[s], decisions=len(dec),
                          agree_within1=bool(abs(sc - codes[s]) <= 1))
        names2 = [d_deck_cc(f"d_cand_{fam}_trim_s{s}_{c}", c, codes[s], seed=s)
                  for s in SEEDS for c in (hot, cold)]
        bad += run_trim_decks(names2)
        dt = {(s, c): R.D_of(f"d_cand_{fam}_trim_s{s}_{c}") for s in SEEDS for c in (hot, cold)}
        st = {f"code0_{hot}": R.stats([d0[s] for s in SEEDS]),
              f"trim_{hot}": R.stats([dt[s, hot]["D_uv"] for s in SEEDS]),
              f"trim_{cold}": R.stats([dt[s, cold]["D_uv"] for s in SEEDS])}
        per = [dict(seed=s, code=codes[s], code0_hot=d0[s],
                    trim_hot=dt[s, hot]["D_uv"], trim_cold=dt[s, cold]["D_uv"],
                    nd_max_hot=max(dt[s, hot]["nd1a_max_V"], dt[s, hot]["nd2a_max_V"]),
                    nd_min_hot=min(dt[s, hot]["nd1a_min_V"], dt[s, hot]["nd2a_min_V"]),
                    sar=sar[s]) for s in SEEDS]
        out["families"][fam] = dict(cal_corner=hot, eval_corners=[hot, cold],
            code_range=[min(codes.values()), max(codes.values())],
            clipped=bool(any(abs(v) >= 31 for v in codes.values())),
            headroom_codes=31 - max(abs(v) for v in codes.values()),
            stats=st, per_seed=per)
        print("MC", fam, "codes", [codes[s] for s in SEEDS],
              {k: (v["mean"], v["sd"], v["screen"], v["maxabs"], v["gate_pass"]) for k, v in st.items()}, flush=True)
    out["bad"] = bad
    save("results_trim_mc.json", out); return out


def phase_trimscale():
    """LSB restore: trim ref PFET m16->m11 (unit current x~1.45), nominal only."""
    setup_trim()
    names=[]
    for c in ("ss105","ff105"):
        for code,lab in ((0,"code0"),(16,"codep16"),(-16,"codem16")):
            n=d_deck_cc(f"d_candts_{lab}_{c}",c,code)
            pp=R.M/"decks"/f"{n}.spice"; tt=pp.read_text()
            a="Xref_p pb_trim_p pb_trim_p vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16"
            assert a in tt; pp.write_text(tt.replace(a,a.replace("m=16 par=16","m=11 par=11")))
            names.append(n)
    bad=run_trim_decks(names)
    nom={n:R.D_of(n) for n in names}; out=dict(bad=bad,nominal=nom,lsb_uV={})
    for fam,c in (("ss","ss105"),("ff","ff105")):
        out["lsb_uV"][fam]=round((nom[f"d_candts_codep16_{c}"]["D_uv"]-nom[f"d_candts_codem16_{c}"]["D_uv"])/32,2)
        print("TRIMSCALE",fam,"D0",nom[f"d_candts_code0_{c}"]["D_uv"],"LSB",out["lsb_uV"][fam],flush=True)
    save("results_trimscale.json",out); return out

# ---------------- (3) SAR / cal budget arithmetic ----------------
def phase_sar():
    rng = random.Random(46)
    out = {}
    # SAR meas-noise sensitivity: D0 ~ N(-1100,250) ss-like, LSB85, target-40
    for sig_m in (0, 10, 25, 50, 100):
        res, codes = [], []
        for _ in range(20000):
            d0 = rng.gauss(-1100, 250)
            c, _ = sar_cal.sar_code_model(d0, 85.0, -40.0-42.5, meas_noise_uV=sig_m, rng=rng)  # sign-only SAR picks first code>=target: centre with target-LSB/2
            c = max(-31, min(31, c)); codes.append(c)
            res.append(d0 + c * 85.0 + 40.0)
        out[f"sar_measnoise_{sig_m}uV"] = dict(
            resid_mean_uV=round(statistics.mean(res), 1), resid_sd_uV=round(statistics.stdev(res), 1),
            resid_p99abs_uV=round(sorted(abs(x) for x in res)[int(0.99 * len(res))], 1),
            clip_frac=round(sum(1 for c in codes if abs(c) >= 31) / len(codes), 4))
    # PGA digital fine cal: sigma_in 161uV ss-40 worst, cal meas noise after averaging,
    # drift sigma 6.7uV in-ref (045 ss), digital LSB 5uV in-ref
    for sig_cal in (2, 5, 10, 20):
        sd = math.sqrt(sig_cal ** 2 + 6.7 ** 2 + (5 / math.sqrt(12)) ** 2)
        out[f"pga_digital_cal_measnoise_{sig_cal}uV"] = dict(
            resid_sd_inref_uV=round(sd, 2), screen_3sd_uV=round(3 * sd, 1),
            range_needed_3sd_plus_nominal_uV=round(3 * 161 + 64, 0))
    # cal averaging time: in-band noise 0.60uVrms in-ref over 490Hz -> PSD; averaging tau
    psd = (0.60 ** 2) / 490  # uV^2/Hz approx white in band
    out["cal_averaging"] = {f"tau_{tau_ms}ms": round(math.sqrt(psd / (2 * tau_ms / 1000)), 2)
                            for tau_ms in (1, 5, 10, 50, 100)}
    out["note"] = ("SAR resid incl half-LSB quantisation; meas noise = std of averaged D "
                   "sign measurement. PGA cal PSD approx from 045 LPF50k total, labelled estimate.")
    print(json.dumps(out, indent=1), flush=True)
    save("results_sar.json", out); return out

if __name__ == "__main__":
    which = sys.argv[1:] or ["lpf", "trim", "sar"]
    for w in which:
        print("===", w, flush=True); globals()["phase_" + w]()
    print("DONE", which)
