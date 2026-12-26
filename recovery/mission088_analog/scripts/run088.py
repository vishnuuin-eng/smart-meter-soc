#!/usr/bin/env python3
"""Mission088 analog: decouple Ron from charge. inW2 + swi1.5 (087 best) x
{base L0.5, short L0.28 (=PDK min, verified), short L0.30, boosted-gate +0.9V
ideal split n/p clocks at L0.5}. Copy-modified transform logic from run087.
Same pre-registered gate: fold<=0.55uV ss105 f1, asym<=0.5% all corners,
|gain err|<=2%, system SNDR20>=85dB (086 ADC select RSS, as 087).
Plus Ron vs Vcm 0.2..3.1 PVT, standalone TG injection/feedthrough/leakage,
settling proxy + oxide bound from tran. NO push, production frozen/HOLD.
Labels [M] measured [E] arithmetic [U] unqualified/idealised."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
t0 = time.time()
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}
# cand -> (switch L um, boost V)
CANDS = {"base_L50": (0.5, 0.0), "short_L28": (0.28, 0.0),
         "short_L30": (0.30, 0.0), "boost_L50": (0.5, 0.9)}
W_SW = 1.5
pga_tmpl = (REC / "mission069_analog/decks/pga_swi03_swm10_ss105_dc0.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd", "069 tmpl drift"

def transform(cand):
    L, boost = CANDS[cand]; t = pga_tmpl
    assert t.count("w=10u l=2u m=24 par=24") == 2
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")  # inW2
    assert t.count("w=0.3u l=0.5u") == 16
    t = t.replace("w=0.3u l=0.5u", f"w={W_SW}u l={L}u")
    if boost:
        # split chop into ideal boosted n/p clocks (ports + instantiations)
        assert t.count("chop chop_b chbr chbr_b") == 4, t.count("chop chop_b chbr chbr_b")
        t = t.replace("chop chop_b chbr chbr_b", "chn chn_b chp chp_b chbr chbr_b")
        out = []
        for ln in t.splitlines():
            if re.match(r'Xswi\d+n ', ln):
                ln = ln.replace(" chop_b ", " chn_b ").replace(" chop ", " chn ")
            elif re.match(r'Xswi\d+p ', ln):
                ln = ln.replace(" chop_b ", " chp_b ").replace(" chop ", " chp ")
            out.append(ln)
        t = "\n".join(out) + "\n"
    return t

def cornerize(t, corner):
    lib, temp, vdd = CORNERS[corner]
    t = t.replace("sm141064.ngspice ss\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_ss", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=105", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.0", f"Vdd vdd 0 {vdd}")
    t = t.replace("PULSE(3.0 0", f"PULSE({vdd} 0").replace("PULSE(0 3.0", f"PULSE(0 {vdd}")
    return t

def boost_clocks_tran(t, vdd, boost):
    # original (post-cornerize): Vchop PULSE(vdd 0 1.162703u 30n 30n 1.188703u ..)
    #                            Vchopb PULSE(0 vdd 1.194703u 30n 30n 1.186703u ..)
    hi, lo = vdd + boost, -boost
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
               f'Vchn chn 0 PULSE({hi} 0 1.162703u 30n 30n 1.188703u 2.441406u)\n'
               f'Vchp chp 0 PULSE({vdd} {lo} 1.162703u 30n 30n 1.188703u 2.441406u)', t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)',
               f'Vchnb chn_b 0 PULSE(0 {hi} 1.194703u 30n 30n 1.186703u 2.441406u)\n'
               f'Vchpb chp_b 0 PULSE({lo} {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)', t)
    assert "Vchn chn" in t and "Vchpb chp_b" in t
    return t

def tran_deck(name, cand, corner, dv):
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    t = cornerize(transform(cand), corner)
    if boost: t = boost_clocks_tran(t, vdd, boost)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace("Vin vin 0 1.45", f"Vin vin 0 {1.45 + dv/1000:.4f}")
    t = t.replace(".tran 1n 48.82812u 0 2n uic", ".tran 2n 24.41406u 0 2n uic")
    clocks = "v(chn) v(chn_b) v(chp) v(chp_b)" if boost else "v(chop) v(chop_b)"
    t = re.sub(r'write \S+raw.*',
               f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
               f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) {clocks}', t)
    return t

def noise_deck(name, cand, corner):
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    t = cornerize(transform(cand), corner)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace(".lib", ".param fnoicor=1\n.lib", 1)
    if boost:
        hi, lo = vdd + boost, -boost
        t = re.sub(r'Vchop chop 0 PULSE\(.*\)', f'Vchn chn 0 {hi}\nVchp chp 0 {vdd}', t)
        t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)', f'Vchnb chn_b 0 0\nVchpb chp_b 0 {lo}', t)
    else:
        t = re.sub(r'Vchop chop 0 PULSE\(.*\)', f'Vchop chop 0 {vdd}', t)
        t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)', 'Vchopb chop_b 0 0', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)', 'Vchbr chbr 0 1.6', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)', 'Vchbrb chbr_b 0 0', t)
    t = t.replace("Vin vin 0 1.45", "Vin vin 0 1.45 ac 1")
    t = re.sub(r'\.ic .*\n', '', t)
    t = re.sub(r'\.tran .*\n\.control\nrun\nset filetype=ascii\nwrite .*?\n\.endc',
               f""".control
op
print v(out) i(vdd)
ac dec 20 1 100meg
wrdata {M}/raw/{name}_ac.txt frequency vm(out) vp(out)
noise v(out) Vin dec 20 1 3meg
setplot noise1
wrdata {M}/raw/{name}.txt frequency onoise_spectrum inoise_spectrum
.endc""", t, flags=re.S)
    return t

def gate_levels(cand, corner):
    """(n_on, n_off, p_on, p_off)"""
    vdd = CORNERS[corner][2]; boost = CANDS[cand][1]
    return vdd + boost, 0.0, -boost, vdd

def ron_deck(name, cand, corner):
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    non, noff, pon, poff = gate_levels(cand, corner)
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor=1
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
Vdd vdd 0 {vdd}
Vgn gn 0 {non}
Vgp gp 0 {pon}
Vsrc src 0 1.45
Vdrn drn src 0.01
Xn src gn drn 0 nfet_03v3 w={W_SW}u l={L}u m=1 par=1
Xp src gp drn vdd pfet_03v3 w={W_SW}u l={L}u m=1 par=1
.control
dc Vsrc 0.2 3.1 0.1
wrdata {M}/raw/{name}.txt v(src) i(vdrn)
.endc
.end
"""

def tg_inj_deck(name, cand, corner, vcm):
    """TG on->off into 1pF load, src=Vcm stiff. Delta-V = injection+feedthrough."""
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    non, noff, pon, poff = gate_levels(cand, corner)
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor=1
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
Vdd vdd 0 {vdd}
Vsrc src 0 {vcm}
Vgn gn 0 PULSE({non} {noff} 1u 30n 30n 2u 4u)
Vgp gp 0 PULSE({pon} {poff} 1u 30n 30n 2u 4u)
Xn src gn ld 0 nfet_03v3 w={W_SW}u l={L}u m=1 par=1
Xp src gp ld vdd pfet_03v3 w={W_SW}u l={L}u m=1 par=1
Cld ld 0 1p
.ic v(ld)={vcm}
.tran 1n 3u 0 1n uic
.control
run
set filetype=ascii
write {M}/raw/{name}.raw v(ld) v(gn) v(gp)
.endc
.end
"""

def tg_ft_deck(name, cand, corner, vcm=1.45):
    """TG OFF, src step +-100mV around Vcm, 1pF load: signal feedthrough."""
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    non, noff, pon, poff = gate_levels(cand, corner)
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor=1
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
Vdd vdd 0 {vdd}
Vsrc src 0 PULSE({vcm-0.1} {vcm+0.1} 1u 10n 10n 1u 4u)
Vgn gn 0 {noff}
Vgp gp 0 {poff}
Xn src gn ld 0 nfet_03v3 w={W_SW}u l={L}u m=1 par=1
Xp src gp ld vdd pfet_03v3 w={W_SW}u l={L}u m=1 par=1
Cld ld 0 1p
.ic v(ld)={vcm-0.1}
.tran 1n 3u 0 1n uic
.control
run
set filetype=ascii
write {M}/raw/{name}.raw v(ld) v(src)
.endc
.end
"""

def tg_leak_deck(name, cand, corner):
    """TG OFF leakage, Vds=+/-100mV around 1.45V (two TGs in one deck)."""
    lib, temp, vdd = CORNERS[corner]; L, boost = CANDS[cand]
    non, noff, pon, poff = gate_levels(cand, corner)
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor=1
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
Vdd vdd 0 {vdd}
Vgn gn 0 {noff}
Vgp gp 0 {poff}
Vsrc1 src1 0 1.45
Vdrn1 drn1 0 1.55
Xn1 src1 gn drn1 0 nfet_03v3 w={W_SW}u l={L}u m=1 par=1
Xp1 src1 gp drn1 vdd pfet_03v3 w={W_SW}u l={L}u m=1 par=1
Vsrc2 src2 0 1.45
Vdrn2 drn2 0 1.35
Xn2 src2 gn drn2 0 nfet_03v3 w={W_SW}u l={L}u m=1 par=1
Xp2 src2 gp drn2 vdd pfet_03v3 w={W_SW}u l={L}u m=1 par=1
.control
op
print i(vdrn1) i(vdrn2)
.endc
.end
"""

jobs = []; meta = {}
def add(name, deck, kind, **kw):
    jobs.append((name, deck)); meta[name] = dict(kind=kind, **kw)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

for cand in CANDS:
    n = f"pganoise_{cand}_ss105_f1"
    add(n, noise_deck(n, cand, "ss105"), "pganoise", cand=cand, corner="ss105")
    for corner in CORNERS:
        for dv in (-20, 0, 20):
            n = f"pga_{cand}_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, cand, corner, dv), "pga", cand=cand, corner=corner, dv=dv)
        n = f"ron_{cand}_{corner}"
        add(n, ron_deck(n, cand, corner), "ron", cand=cand, corner=corner)
    for corner in ("ss105", "ffm40"):
        for vcm in (0.5, 1.45, 2.5):
            n = f"tginj_{cand}_{corner}_vcm{str(vcm).replace('.','p')}"
            add(n, tg_inj_deck(n, cand, corner, vcm), "tginj", cand=cand, corner=corner, vcm=vcm)
        n = f"tgft_{cand}_{corner}"
        add(n, tg_ft_deck(n, cand, corner), "tgft", cand=cand, corner=corner)
    for corner in ("ss105", "tt27", "ffm40"):
        n = f"tgleak_{cand}_{corner}"
        add(n, tg_leak_deck(n, cand, corner), "tgleak", cand=cand, corner=corner)

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    if (M / f"logs/{name}.log").exists(): return name, 0
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        (M / f"logs/{name}.log").write_text(r.stdout + r.stderr)
        return name, r.returncode
    except Exception as e:
        (M / f"logs/{name}.log").write_text(f"EXC {e}"); return name, 99

with concurrent.futures.ThreadPoolExecutor(3) as ex:
    rcs = list(ex.map(run_one, jobs))
print("decks", len(jobs), "rc_nonzero", [x for x in rcs if x[1] != 0], flush=True)

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
out = {"meta": dict(ngspice=NG, decks=len(jobs),
    source069_pga_sha256=hashlib.sha256(pga_tmpl.encode()).hexdigest(),
    candidates={k: dict(switch_w_um=W_SW, switch_l_um=v[0], boost_V=v[1]) for k, v in CANDS.items()},
    preregistered_gate=dict(fold_resid_uV_max=0.55, asym_pct_max=0.5,
        gain_err_pct_abs_max=2.0, system_sndr20_dB_min=85.0),
    pdk_min_L=dict(
        model="sm141064.ngspice: .subckt nfet_03v3/pfet_03v3 default l=2.8e-7; "
              "all 16 bins lmin=2.8e-7 (first bin 0.28-0.5um)",
        drc="klayout poly2.rb PL.2_LV gate width (channel length) 0.28um; "
            "3.3V devices are non-dualgate (comp.rb comp_3p3v = not v5_xtor/dualgate; "
            "dualgate = 5/6V thick gate, PL.2_MV 0.6/0.5/0.7/0.55um does not apply)",
        model_file_sha256=sha(f"{PDK}/sm141064.ngspice"),
        drc_poly2_sha256=sha(str(pathlib.Path.home()) +
            "/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/rule_decks/poly2.rb"),
        qualified_min_L_um=0.28),
    boost_note="[U] ideal split boosted clocks, no bootstrap cap/driver/level-shifter; "
               "n on=Vdd+0.9 off=0, p on=-0.9 off=Vdd, same 30n edges/timing as chop")}

def psd_integ(f, psd, f1, f2):
    m = (f >= f1) & (f <= f2); return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
def fold_residual(f, psd, fc=409600.0, f1=1, f2=500):
    fb = np.linspace(f1, f2, 200); sb = np.zeros_like(fb)
    for k in (1, 3, 5, 7):
        w = 8 / (math.pi**2 * k**2)
        sb += w * (np.interp(k*fc+fb, f, psd) + np.interp(k*fc-fb, f, psd)) / 2
    return float(np.sqrt(np.trapz(sb, fb)) * 1e6)

pgn = {}
for n, mt in meta.items():
    if mt["kind"] != "pganoise": continue
    a = np.loadtxt(M / f"raw/{n}.txt"); f = a[:, 0]; ino = a[:, 5]**2
    ac = np.loadtxt(M / f"raw/{n}_ac.txt"); fa, vm = ac[:, 0], ac[:, 4]
    g50 = float(np.interp(50, fa, vm)); above = fa[vm > g50 / math.sqrt(2)]
    log = (M / f"logs/{n}.log").read_text()
    idd = re.search(r'i\(vdd\)\s*=\s*([-+.0-9eE]+)', log)
    pgn[n] = dict(cand=mt["cand"], corner=mt["corner"],
        inref_unchopped_uV=round(psd_integ(f, ino, 1, 500), 3),
        psd_fc_nVrtHz=round(float(np.interp(409600, f, np.sqrt(ino))) * 1e9, 2),
        fold_resid_uV=round(fold_residual(f, ino), 4),
        ac_gain_50Hz=round(g50, 3),
        ac_peak_dB_rel=round(20*math.log10(vm.max()/g50), 2),
        ac_bw_kHz=round(float(above.max())/1e3, 1) if len(above) else None,
        idd_uA=round(abs(float(idd.group(1)))*1e6, 1) if idd else None)
out["pga_noise_ss105_f1"] = pgn
for k in sorted(pgn): print(k, pgn[k], flush=True)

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
    vals = []; i += 1; row = []
    for ln in lines[i:]:
        p = ln.split()
        if not p: continue
        try: nums = [float(x) for x in p]
        except Exception: continue
        row = nums[1:] if len(row) == 0 and len(nums) >= 2 else row + nums
        if len(row) >= len(vars_): vals.append(row[:len(vars_)]); row = []
    a = np.array(vals); return {v: a[:, j] for j, v in enumerate(vars_)}

def tran_stats(name, cand):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    m = t >= 19.53125e-6  # last 2 chop periods, as 086/087
    # settling proxy: v(out) 50ns before each of last 4 half-period boundaries
    # (boundaries approx 1.162703u + k*1.220703u) vs period mean, in-ref /8
    bounds = [1.162703e-6 + k*1.220703e-6 for k in range(16, 20)]
    samp = [float(np.interp(b-50e-9, t, vv)) for b in bounds]
    mean = float(np.mean(vv[m]))
    # oxide bound: simultaneous clock extremes vs switch-terminal extremes
    terms = np.vstack([dd[k] for k in
        ("v(inp)", "v(inn)", "v(xpga.g1)", "v(xpga.g2)", "v(xbuf.g1)", "v(xbuf.g2)")])
    ckeys = [k for k in dd if k.startswith("v(ch")]
    clocks = np.vstack([dd[k] for k in ckeys])
    def oxide(mask):
        hi = clocks[:, mask].max(axis=0); lo = clocks[:, mask].min(axis=0)
        tmin = terms[:, mask].min(axis=0); tmax = terms[:, mask].max(axis=0)
        return float(max(np.max(hi - tmin), np.max(tmax - lo)))
    return dict(mean=mean, ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
                idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3),
                settle_endphase_dev_uV_inref=round(max(abs(s-mean) for s in samp)/8*1e6, 1),
                settle_samp_spread_mV=round((max(samp)-min(samp))*1e3, 3),
                oxide_bound_all_V=round(oxide(np.ones_like(t, bool)), 3),
                oxide_bound_settled_V=round(oxide(m), 3),
                term_min_all_V=round(float(terms.min()), 3),
                term_max_all_V=round(float(terms.max()), 3),
                term_min_settled_V=round(float(terms[:, m].min()), 3),
                term_max_settled_V=round(float(terms[:, m].max()), 3),
                clock_min_V=round(float(clocks.min()), 3),
                clock_max_V=round(float(clocks.max()), 3))
def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_avg=round((gp+gm)/2, 4), gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
        asym_pct=round(abs(gp-gm)/8*100, 3),
        offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
        ripple_pp_mV=round(st[20]["ripple_mV"], 2), ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
        idd_mA=round(st[0]["idd_mA"], 4),
        settle_dev_uV_inref_max=max(st[dv]["settle_endphase_dev_uV_inref"] for dv in st),
        settle_spread_mV_max=max(st[dv]["settle_samp_spread_mV"] for dv in st),
        oxide_bound_all_V=max(st[dv]["oxide_bound_all_V"] for dv in st),
        oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st),
        term_range_all_V=[min(st[dv]["term_min_all_V"] for dv in st),
                          max(st[dv]["term_max_all_V"] for dv in st)],
        term_range_settled_V=[min(st[dv]["term_min_settled_V"] for dv in st),
                              max(st[dv]["term_max_settled_V"] for dv in st)],
        clock_range_V=[min(st[dv]["clock_min_V"] for dv in st),
                       max(st[dv]["clock_max_V"] for dv in st)])

pga = {}
for cand in CANDS:
    for corner in CORNERS:
        st = {dv: tran_stats(f"pga_{cand}_{corner}_{dvtag(dv)}", cand) for dv in (-20, 0, 20)}
        pga[f"{cand}_{corner}"] = gain_metrics(st)
out["pga_tran_chopped"] = pga
for k in sorted(pga): print("PGA", k, pga[k], flush=True)

ron = {}
for n, mt in meta.items():
    if mt["kind"] != "ron": continue
    a = np.loadtxt(M / f"raw/{n}.txt"); vcm, cur = a[:, 0], np.abs(a[:, 3])
    r = 0.010 / cur
    vdd = CORNERS[mt["corner"]][2]
    inrail = vcm <= vdd + 1e-9
    ron[n] = dict(cand=mt["cand"], corner=mt["corner"], vdd=vdd,
        vcm_V=[round(float(x), 2) for x in vcm],
        ron_ohm=[round(float(x), 1) for x in r],
        ron_at_1p45_ohm=round(float(np.interp(1.45, vcm, r)), 1),
        ron_max_inrail_ohm=round(float(r[inrail].max()), 1),
        vcm_at_ron_max_inrail=round(float(vcm[inrail][np.argmax(r[inrail])]), 2),
        ron_min_inrail_ohm=round(float(r[inrail].min()), 1),
        note_above_vdd="Vcm>vdd points include bulk-diode conduction, not Ron")
out["switch_TG_ron_vs_vcm_Vds10mV"] = ron
for k in sorted(ron): print("RON", k, {x: ron[k][x] for x in
    ("ron_at_1p45_ohm", "ron_max_inrail_ohm", "vcm_at_ron_max_inrail", "ron_min_inrail_ohm")})

inj = {}
for n, mt in meta.items():
    if mt["kind"] != "tginj": continue
    dd = parse_raw(M / f"raw/{n}.raw"); t, v = dd["time"], dd["v(ld)"]
    pre = float(np.mean(v[(t >= 0.8e-6) & (t <= 0.95e-6)]))
    post = float(np.mean(v[(t >= 2.5e-6) & (t <= 3.0e-6)]))
    inj[n] = dict(cand=mt["cand"], corner=mt["corner"], vcm=mt["vcm"], cload_pF=1.0,
        pre_V=round(pre, 5), post_V=round(post, 5),
        delta_mV=round((post-pre)*1e3, 3), Q_fC=round((post-pre)*1e3, 3),  # 1pF: mV=fC
        peak_dev_mV=round(float(np.max(np.abs(v[(t>=1e-6)]-pre)))*1e3, 3))
out["tg_injection_1pF"] = inj
for k in sorted(inj): print("INJ", k, inj[k])

ft = {}
for n, mt in meta.items():
    if mt["kind"] != "tgft": continue
    dd = parse_raw(M / f"raw/{n}.raw"); t, v = dd["time"], dd["v(ld)"]
    pre = float(np.mean(v[(t >= 0.8e-6) & (t <= 0.95e-6)]))
    post = float(np.mean(v[(t >= 1.8e-6) & (t <= 1.95e-6)]))
    ft[n] = dict(cand=mt["cand"], corner=mt["corner"], cload_pF=1.0, src_step_mV=200,
        delta_mV=round((post-pre)*1e3, 4), ft_ratio=round((post-pre)/0.2, 6),
        ft_dB=round(20*math.log10(abs(post-pre)/0.2), 1) if post != pre else None)
out["tg_feedthrough_off_1pF"] = ft
for k in sorted(ft): print("FT", k, ft[k])

leak = {}
for n, mt in meta.items():
    if mt["kind"] != "tgleak": continue
    log = (M / f"logs/{n}.log").read_text()
    i1 = re.search(r'i\(vdrn1\)\s*=\s*([-+.0-9eE]+)', log)
    i2 = re.search(r'i\(vdrn2\)\s*=\s*([-+.0-9eE]+)', log)
    leak[n] = dict(cand=mt["cand"], corner=mt["corner"],
        I_off_Vds_p100mV_pA=round(abs(float(i1.group(1)))*1e12, 3) if i1 else None,
        I_off_Vds_m100mV_pA=round(abs(float(i2.group(1)))*1e12, 3) if i2 else None)
out["tg_leakage_off"] = leak
for k in sorted(leak): print("LEAK", k, leak[k])

# system SNDR: 086 ADC select model + measured PGA resid (identical to 087)
adc086 = json.load(open(REC/"mission086_analog/results/results086_adc.json"))["sndr500_behavioural"]
def noise_from_sndr(amp_pk, sndr): return amp_pk/math.sqrt(2)/10**(sndr/20)*1e6
adc20_uV = noise_from_sndr(0.020, adc086["amp20mV_g8_select_ktc2_inW4_fold_ref30"]["median"])
adc20_ktc8_uV = noise_from_sndr(0.020, adc086["amp20mV_g8_select_ktc8_inW4_fold_ref30"]["median"])
def sndr(amp_pk, tot_uV): return round(20*math.log10(amp_pk/math.sqrt(2)*1e6/tot_uV), 2)
sys_e = dict(adc_side_prePGA_uV_ktc2=round(adc20_uV, 4),
             adc_side_prePGA_uV_ktc8=round(adc20_ktc8_uV, 4), per_cand={})
for cand in CANDS:
    r = pgn[f"pganoise_{cand}_ss105_f1"]["fold_resid_uV"]
    tot = math.sqrt(r**2 + adc20_uV**2); tot8 = math.sqrt(r**2 + adc20_ktc8_uV**2)
    sys_e["per_cand"][cand] = dict(pga_fold_resid_uV=r, total_uV=round(tot, 4),
        sndr20_system_dB=sndr(0.020, tot), sndr20_ktc8_dB=sndr(0.020, tot8),
        sndr20_pga_only_dB=sndr(0.020, r))
out["system_sndr_E_rss"] = sys_e
print("SYS_E", json.dumps(sys_e, indent=1), flush=True)

gate = {}
for cand in CANDS:
    r = pgn[f"pganoise_{cand}_ss105_f1"]["fold_resid_uV"]
    asym = max(pga[f"{cand}_{c}"]["asym_pct"] for c in CORNERS)
    asym_c = max(CORNERS, key=lambda c: pga[f"{cand}_{c}"]["asym_pct"])
    gerr = max(abs(pga[f"{cand}_{c}"]["gain_err_pct"]) for c in CORNERS)
    gerr_c = max(CORNERS, key=lambda c: abs(pga[f"{cand}_{c}"]["gain_err_pct"]))
    s20 = sys_e["per_cand"][cand]["sndr20_system_dB"]
    oxide = max(pga[f"{cand}_{c}"]["oxide_bound_all_V"] for c in CORNERS)
    oxide_s = max(pga[f"{cand}_{c}"]["oxide_bound_settled_V"] for c in CORNERS)
    gate[cand] = dict(fold_resid_uV=r, fold_pass=bool(r <= 0.55),
        asym_max_pct=asym, asym_worst_corner=asym_c, asym_pass=bool(asym <= 0.5),
        gain_err_max_pct=gerr, gain_worst_corner=gerr_c, gain_pass=bool(gerr <= 2.0),
        sndr20_dB=s20, sndr_pass=bool(s20 >= 85.0),
        oxide_bound_all_V=oxide, oxide_bound_settled_V=oxide_s,
        oxide_vs_3p6_pass_all=bool(oxide <= 3.6), oxide_vs_3p6_pass_settled=bool(oxide_s <= 3.6))
    gate[cand]["ALL_PASS"] = bool(all(gate[cand][k] for k in
        ("fold_pass", "asym_pass", "gain_pass", "sndr_pass")))
out["gate_verdict"] = gate
print("GATE", json.dumps(gate, indent=1))
out["meta"]["elapsed_s"] = round(time.time()-t0, 1)
json.dump(out, open(M/"results/results088.json", "w"), indent=1)
print("DONE088 elapsed_s", round(time.time()-t0, 1))
