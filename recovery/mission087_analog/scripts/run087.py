#!/usr/bin/env python3
"""Mission087 SINGLE decisive co-design (isolated, NO push, production frozen).
inW2 (input m48 both cores) + input-switch W sweep ONLY 0.5/0.75/1.0/1.5 um
(both pga_core+buf_core, 16 TG devices), plain + half-size dummy TG at gate
nodes g1/g2 (tran ss105/ffm40 only; 1 noise check). Copy-modified from 086.
PRE-REGISTERED GATE (before any 087 run): fold resid <=0.55 uVrms (ss105,f1)
AND asym <=0.5% (all tran corners) AND |gain err| <=2% all corners (cal-able
assumption, single-point gain cal) AND system SNDR20 >=85 dB.
Device tran-noise/PSS: ngspice-42 has TRNOISE *source* only, no device
tran-noise -> NOT_RUN; folding validated time-domain instead [E on M PSD].
Labels [M] measured [E] arithmetic/model [U] unqualified."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
t0 = time.time()
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}
SWI = {"swi05": 0.5, "swi075": 0.75, "swi10": 1.0, "swi15": 1.5}
pga_tmpl = (REC / "mission069_analog/decks/pga_swi03_swm10_ss105_dc0.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd", "069 tmpl drift"

def transform(swi_tag, dummy=False):
    t = pga_tmpl; w = SWI[swi_tag]
    assert t.count("w=10u l=2u m=24 par=24") == 2  # pga_core input pair only (buf m=8)
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")  # inW2
    assert t.count("w=0.3u l=0.5u") == 16, t.count("w=0.3u l=0.5u")
    t = t.replace("w=0.3u l=0.5u", f"w={w}u l=0.5u")
    if dummy:
        dw = w / 2
        for core in ("pga_core", "buf_core"):
            # insert before .ends <core>: half-size dummy TG, S/D shorted to gate
            # node, opposite-phase gates (n: chop_b, p: chop)
            ins = "".join(
                f"Xdum{g}n {g} chop_b {g} vss nfet_03v3 w={dw}u l=0.5u m=1 par=1\n"
                f"Xdum{g}p {g} chop {g} vdd pfet_03v3 w={dw}u l=0.5u m=1 par=1\n"
                for g in ("g1", "g2"))
            t = t.replace(f".ends {core}", ins + f".ends {core}", 1)
    return t

def cornerize(t, corner):
    lib, temp, vdd = CORNERS[corner]
    t = t.replace("sm141064.ngspice ss\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_ss", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=105", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.0", f"Vdd vdd 0 {vdd}")
    t = t.replace("PULSE(3.0 0", f"PULSE({vdd} 0").replace("PULSE(0 3.0", f"PULSE(0 {vdd}")
    return t

def tran_deck(name, swi, corner, dv, dummy=False):
    t = cornerize(transform(swi, dummy), corner)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace("Vin vin 0 1.45", f"Vin vin 0 {1.45 + dv/1000:.4f}")
    t = t.replace(".tran 1n 48.82812u 0 2n uic", ".tran 2n 24.41406u 0 2n uic")
    t = re.sub(r'write \S+raw.*', f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid)', t)
    return t

def noise_deck(name, swi, corner, dummy=False):
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(swi, dummy), corner)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace(".lib", ".param fnoicor=1\n.lib", 1)  # after design include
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

def ron_deck(name, swi, corner):
    """Single input TG (n+p as in core), Vcm=1.45, Vds=10mV, gates full rail."""
    lib, temp, vdd = CORNERS[corner]; w = SWI[swi]
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor=1
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
Vdd vdd 0 {vdd}
Vghi ghi 0 {vdd}
Vsrc src 0 1.45
Vdrn drn 0 1.46
Xn src ghi drn 0 nfet_03v3 w={w}u l=0.5u m=1 par=1
Xp src 0 drn vdd pfet_03v3 w={w}u l=0.5u m=1 par=1
.control
op
print i(Vdrn) i(Vsrc)
.endc
.end
"""

jobs = []; meta = {}
def add(name, deck, kind, **kw):
    jobs.append((name, deck)); meta[name] = dict(kind=kind, **kw)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

for swi in SWI:
    for corner in CORNERS:
        n = f"pganoise_inW2_{swi}_{corner}_f1"
        add(n, noise_deck(n, swi, corner), "pganoise", swi=swi, corner=corner, dummy=False)
        for dv in (-20, 0, 20):
            n = f"pga_inW2_{swi}_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, swi, corner, dv), "pga", swi=swi, corner=corner, dv=dv, dummy=False)
    for corner in (("ss105", "ffm40") if swi in ("swi075", "swi10") else ()):  # dummy CPU-trimmed to mid widths
        for dv in (-20, 0, 20):
            n = f"pga_inW2_{swi}dum_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, swi, corner, dv, dummy=True), "pga", swi=swi, corner=corner, dv=dv, dummy=True)
    for corner in ("ss105", "tt27", "ffm40"):
        n = f"ron_{swi}_{corner}"
        add(n, ron_deck(n, swi, corner), "ron", swi=swi, corner=corner)
n = "pganoise_inW2_swi10dum_ss105_f1"
add(n, noise_deck(n, "swi10", "ss105", dummy=True), "pganoise", swi="swi10", corner="ss105", dummy=True)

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

out = {"meta": dict(ngspice=NG, decks=len(jobs), elapsed_s=round(time.time()-t0, 1),
    source069_pga_sha256=hashlib.sha256(pga_tmpl.encode()).hexdigest(),
    preregistered_gate=dict(fold_resid_uV_max=0.55, asym_pct_max=0.5,
        gain_err_pct_abs_max=2.0, system_sndr20_dB_min=85.0),
    tran_noise_device="NOT_RUN (ngspice-42: TRNOISE source only, no device tran-noise/PSS)")}

def psd_integ(f, psd, f1, f2):
    m = (f >= f1) & (f <= f2); return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
def fold_residual(f, psd, fc=409600.0, f1=1, f2=500):
    fb = np.linspace(f1, f2, 200); sb = np.zeros_like(fb)
    for k in (1, 3, 5, 7):
        w = 8 / (math.pi**2 * k**2)
        sb += w * (np.interp(k*fc+fb, f, psd) + np.interp(k*fc-fb, f, psd)) / 2
    return float(np.sqrt(np.trapz(sb, fb)) * 1e6)

pgn = {}; psd_store = {}
for n, mt in meta.items():
    if mt["kind"] != "pganoise": continue
    a = np.loadtxt(M / f"raw/{n}.txt"); f = a[:, 0]; ino = a[:, 5]**2
    psd_store[n] = (f, ino)
    ac = np.loadtxt(M / f"raw/{n}_ac.txt"); fa, vm = ac[:, 0], ac[:, 4]
    g50 = float(np.interp(50, fa, vm)); above = fa[vm > g50 / math.sqrt(2)]
    log = (M / f"logs/{n}.log").read_text()
    idd = re.search(r'i\(vdd\)\s*=\s*([-+.0-9eE]+)', log)
    pgn[n] = dict(swi=mt["swi"], corner=mt["corner"], dummy=mt["dummy"],
        inref_unchopped_uV=round(psd_integ(f, ino, 1, 500), 3),
        psd_fc_nVrtHz=round(float(np.interp(409600, f, np.sqrt(ino))) * 1e9, 2),
        psd_100k_nVrtHz=round(float(np.interp(100000, f, np.sqrt(ino))) * 1e9, 2),
        fold_resid_uV=round(fold_residual(f, ino), 4),
        ac_gain_50Hz=round(g50, 3),
        ac_peak_dB_rel=round(20*math.log10(vm.max()/g50), 2),
        ac_bw_kHz=round(float(above.max())/1e3, 1) if len(above) else None,
        idd_uA=round(abs(float(idd.group(1)))*1e6, 1) if idd else None)
out["pga_noise_static_f1"] = pgn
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

def tran_stats(name):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    m = t >= 19.53125e-6  # last 2 chop periods, as 086
    return dict(mean=float(np.mean(vv[m])), ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
                idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3))
def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_avg=round((gp+gm)/2, 4), gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
        asym_pct=round(abs(gp-gm)/8*100, 3),
        offset_out_uV=round((st[0]["mean"]-1.45)*1e6, 1),
        offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
        ripple_pp_mV=round(st[20]["ripple_mV"], 2), ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
        idd_mA=round(st[0]["idd_mA"], 4))

pga = {}
for swi in SWI:
    for corner in CORNERS:
        st = {dv: tran_stats(f"pga_inW2_{swi}_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
        pga[f"{swi}_{corner}"] = gain_metrics(st)
    for corner in (("ss105", "ffm40") if swi in ("swi075", "swi10") else ()):
        st = {dv: tran_stats(f"pga_inW2_{swi}dum_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
        pga[f"{swi}dum_{corner}"] = gain_metrics(st)
out["pga_tran_chopped"] = pga
for k in sorted(pga): print("PGA", k, pga[k], flush=True)

ron = {}
for n, mt in meta.items():
    if mt["kind"] != "ron": continue
    log = (M / f"logs/{n}.log").read_text()
    i = re.search(r'i\(vdrn\)\s*=\s*([-+.0-9eE]+)', log)
    cur = abs(float(i.group(1))) if i else None
    ron[n] = dict(swi=mt["swi"], corner=mt["corner"], I_uA=round(cur*1e6, 3) if cur else None,
                  Ron_ohm=round(0.010/cur, 1) if cur else None)
out["switch_TG_ron_Vcm1p45_Vds10mV"] = ron
for k in sorted(ron): print("RON", k, ron[k])

# ---- folding validation: time-domain synthetic [E on M PSD] ----
def td_fold_check(name, seed=7):
    f, psd = psd_store[name]
    fc = 409600.0; fs = 16*fc; N = 2**23
    rng = np.random.default_rng(seed)
    fr = np.fft.rfftfreq(N, 1/fs)
    # log-log interp measured PSD; flat extrapolate above 3MHz [U], below 1Hz flat
    lp = np.interp(np.log10(np.maximum(fr, 1.0)), np.log10(f), np.log10(psd))
    S = 10**lp; S[0] = 0
    spec = np.sqrt(S*fs*N/2) * np.exp(1j*rng.uniform(0, 2*np.pi, len(fr)))
    spec[0] = 0
    x = np.fft.irfft(spec, N)
    sq = np.where((np.arange(N) % 16) < 8, 1.0, -1.0)  # chop demod square
    y = x * sq
    Y = np.fft.rfft(y); df = fs/N
    psd_y = (np.abs(Y)**2) * 2 / (fs*N)  # one-sided PSD V^2/Hz
    m = (fr >= 1) & (fr <= 500)
    return round(float(np.sqrt(np.sum(psd_y[m])*df)*1e6), 4)
# white-noise analytic check: resid = en*sqrt(499)
val = {}
for swi in ("swi05", "swi10", "swi15"):
    n = f"pganoise_inW2_{swi}_ss105_f1"
    td = [td_fold_check(n, s) for s in (7, 8)]
    val[swi] = dict(fold_integral_uV=pgn[n]["fold_resid_uV"], td_seeds_uV=td,
                    td_median_uV=round(float(np.median(td)), 4),
                    ratio_td_over_integral=round(float(np.median(td))/pgn[n]["fold_resid_uV"], 3))
en = 30e-9
val["white_synthetic"] = dict(en_nVrtHz=30, analytic_resid_uV=round(en*math.sqrt(499)*1e6, 4),
    note="folding weights sum to 1 for white PSD: sum_odd 8/(pi^2 k^2)=1")
out["folding_validation_td_E"] = val
print("FOLDVAL", json.dumps(val, indent=1), flush=True)

# ---- system SNDR: 086 ADC select model + measured PGA resid ----
# ADC-side noise (086 select ktc2+inW4fold+ref30, amp20 g8 median 91.01dB)
# referred pre-PGA; amp201 g1 median 94.11dB (PGA bypassed, as 086).
adc086 = json.load(open(REC/"mission086_analog/results/results086_adc.json"))["sndr500_behavioural"]
def noise_from_sndr(amp_pk, sndr): return amp_pk/math.sqrt(2)/10**(sndr/20)*1e6  # uVrms
adc20_uV = noise_from_sndr(0.020, adc086["amp20mV_g8_select_ktc2_inW4_fold_ref30"]["median"])
adc20_ktc8_uV = noise_from_sndr(0.020, adc086["amp20mV_g8_select_ktc8_inW4_fold_ref30"]["median"])
adc201_uV = noise_from_sndr(0.201, adc086["amp201mV_g1_select_ktc2_inW4_fold_ref30"]["median"])
def sndr(amp_pk, tot_uV): return round(20*math.log10(amp_pk/math.sqrt(2)*1e6/tot_uV), 2)
sys_e = dict(adc_side_prePGA_uV_ktc2=round(adc20_uV, 4), adc_side_prePGA_uV_ktc8=round(adc20_ktc8_uV, 4),
             adc201_uV=round(adc201_uV, 3), sndr201_g1_dB=sndr(0.201, adc201_uV),
             budget20_uV=0.795, budget201_uV=7.992, per_swi={})
for swi in SWI:
    r = pgn[f"pganoise_inW2_{swi}_ss105_f1"]["fold_resid_uV"]
    tot = math.sqrt(r**2 + adc20_uV**2); tot8 = math.sqrt(r**2 + adc20_ktc8_uV**2)
    sys_e["per_swi"][swi] = dict(pga_fold_resid_uV=r, total_uV=round(tot, 4),
        sndr20_system_dB=sndr(0.020, tot), sndr20_ktc8_dB=sndr(0.020, tot8),
        sndr20_pga_only_dB=sndr(0.020, r))
out["system_sndr_E_rss"] = sys_e
print("SYS_E", json.dumps(sys_e, indent=1), flush=True)

# behavioural modulator rerun injecting PGA resid (white PSD in 1-500Hz) [E]
FS = 819200.0; KB = 1.380649e-23; N = 327680; NFFT = 262144; DISC = N-NFFT; BIN = 17
FIN = BIN*FS/NFFT
ANCH = dict(f1_uV=6.048, f0_uV=1.859, en_10k_nV=33.8, chop_r=0.0879)  # 086 inW4 ss105
def flicker_seq(rng, sigma_uV):
    if sigma_uV <= 0: return np.zeros(N)
    f = np.fft.rfftfreq(N, 1/FS); f[0] = f[1]
    A = (sigma_uV*1e-6)**2/math.log(500)
    spec = np.sqrt(A/f*FS*N/2)*np.exp(1j*rng.uniform(0, 2*math.pi, len(f))); spec[0] = 0
    return np.fft.irfft(spec, N)
def run_mod(amp, noise_seq):
    x1 = x2 = 0.0; bits = np.empty(N)
    u = amp*np.sin(2*math.pi*FIN*np.arange(N)/FS) + noise_seq
    for i in range(N):
        y = 1.0 if x2 >= 0 else -1.0
        x1 += 0.5*(u[i]-y); x2 += 0.5*(2*x1-y); bits[i] = y
    p = np.abs(np.fft.rfft(bits[DISC:]*np.hanning(NFFT)))**2
    band = int(500/(FS/NFFT)); fund = p[BIN-1:BIN+2].sum()
    return round(float(10*math.log10(fund/(p[1:band+1].sum()-fund))), 2)
def adc_noise_seq(rng, gain, cs_pF=2.0):
    seq = rng.normal(0, math.sqrt(2*KB*378/(cs_pF*1e-12))/gain, N)
    sig_f = math.sqrt(ANCH["f1_uV"]**2-ANCH["f0_uV"]**2)*ANCH["chop_r"]
    seq += flicker_seq(rng, sig_f/gain)
    seq += rng.normal(0, ANCH["en_10k_nV"]*1e-9*math.sqrt(FS/2)/gain, N)
    seq += rng.normal(0, 30e-9*math.sqrt(FS/2)/gain, N)  # ref assumed, as 086
    return seq
beh = {}
for swi in SWI:
    r = pgn[f"pganoise_inW2_{swi}_ss105_f1"]["fold_resid_uV"]
    # PGA resid: white PSD r^2/499 in band -> per-sample sigma at FS (pre-PGA ref)
    sig_samp = r*1e-6*math.sqrt(FS/2/499)
    vals = []
    for seed in (11, 22, 33):
        rng = np.random.default_rng(seed*1000+200)
        seq = adc_noise_seq(rng, 8) + rng.normal(0, sig_samp, N)
        vals.append(run_mod(0.020, seq))
    beh[f"amp20mV_g8_{swi}"] = dict(seeds=vals, median=float(np.median(vals)))
vals = []
for seed in (11, 22, 33):
    rng = np.random.default_rng(seed*1000+2010)
    vals.append(run_mod(0.201, adc_noise_seq(rng, 1)))
beh["amp201mV_g1_select_control_noPGA"] = dict(seeds=vals, median=float(np.median(vals)))
out["system_sndr_behavioural_E"] = beh
print("BEH", beh, flush=True)

# ---- gate verdict + falsification arithmetic ----
gate = {}
for swi in SWI:
    r = pgn[f"pganoise_inW2_{swi}_ss105_f1"]["fold_resid_uV"]
    asym = max(pga[f"{swi}_{c}"]["asym_pct"] for c in CORNERS)
    gerr = max(abs(pga[f"{swi}_{c}"]["gain_err_pct"]) for c in CORNERS)
    s20 = sys_e["per_swi"][swi]["sndr20_system_dB"]
    gate[swi] = dict(fold_resid_uV=r, fold_pass=bool(r <= 0.55),
        asym_max_pct=asym, asym_pass=bool(asym <= 0.5),
        gain_err_max_pct=gerr, gain_pass=bool(gerr <= 2.0),
        sndr20_dB=s20, sndr_pass=bool(s20 >= 85.0))
    gate[swi]["ALL_PASS"] = bool(all(gate[swi][k] for k in
        ("fold_pass", "asym_pass", "gain_pass", "sndr_pass")))
out["gate_verdict"] = gate
print("GATE", json.dumps(gate, indent=1))

# PSD decomposition: PSD_fc^2 = floor^2 + K/W (switch Ron ~1/W) fit on 4 pts ss105
W = np.array([SWI[s] for s in SWI]); P = np.array(
    [pgn[f"pganoise_inW2_{s}_ss105_f1"]["psd_fc_nVrtHz"] for s in SWI])
A = np.vstack([np.ones_like(W), 1/W]).T
coef, *_ = np.linalg.lstsq(A, P**2, rcond=None)
floor_psd = math.sqrt(max(coef[0], 0)); K = coef[1]
# resid vs PSD_fc ratio (measured)
ratio = np.array([pgn[f"pganoise_inW2_{s}_ss105_f1"]["fold_resid_uV"] for s in SWI]) / P
# required: resid<=0.55 -> PSD_fc ceiling; system>=85 -> resid ceiling
resid_sys_max = math.sqrt(0.795**2 - adc20_uV**2)
def req_W(resid_target):
    psd_req = resid_target/float(np.median(ratio))
    if psd_req**2 <= coef[0]: return psd_req, None
    return psd_req, float(K/(psd_req**2-coef[0]))
fals = dict(fit_psd_fc_sq=f"floor^2 + K/W: floor={floor_psd:.2f} nV/rtHz, K={K:.1f} (nV/rtHz)^2*um",
    fit_pred_psd=[round(float(math.sqrt(coef[0]+K/w)), 2) for w in W],
    meas_psd=[round(float(x), 2) for x in P],
    resid_per_psd_fc_uV_per_nV=round(float(np.median(ratio)), 5),
    floor_only_resid_uV=round(floor_psd*float(np.median(ratio)), 4),
    resid_max_for_system85_uV=round(resid_sys_max, 4))
for tag, tgt in (("gate_0p55", 0.55), ("system85", resid_sys_max)):
    psd_req, w_req = req_W(tgt)
    fals[tag] = dict(resid_target_uV=round(tgt, 4), psd_fc_ceiling_nVrtHz=round(psd_req, 2),
                     W_required_um=round(w_req, 2) if w_req else None)
out["falsification_E"] = fals
print("FALS", json.dumps(fals, indent=1))
out["meta"]["elapsed_s"] = round(time.time()-t0, 1)
json.dump(out, open(M/"results/results087.json", "w"), indent=1)
print("DONE087 elapsed_s", round(time.time()-t0, 1))
