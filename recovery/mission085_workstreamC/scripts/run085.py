#!/usr/bin/env python3
"""Mission085 Workstream C: parallel-AFE analog closure experiments.
Transforms Mission069 decks (pga_core OTA follower noise; PGA chopped tran).
Variants: base / inW4 / inW8 / inW4+ks1.10 / inW4+foldW2 / inW4+pcasW2.
PVT noise+AC, mismatch MC offset (follower OP), PGA tran with inW4/inW8.
Production HOLD, no push. Labels [M] measured here, [E] arithmetic."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
t0 = time.time()

src069 = (REC / "mission069_analog/decks/noise_base_ss105_f1.spice").read_text()
core0 = re.search(r'(\.subckt pga_core.*?\.ends pga_core)', src069, re.S).group(1)
assert core0.count("w=10u l=2u m=24 par=24") == 2

def variant_core(v):
    c = core0
    if v in ("inW4", "inW4_ks110", "inW4_foldW2", "inW4_pcasW2"):
        c = c.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=96 par=96")
    if v == "inW8":
        c = c.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=192 par=192")
    if v == "inW4_foldW2":
        assert c.count("w=10u l=6u m=16 par=16") == 2
        c = c.replace("w=10u l=6u m=16 par=16", "w=10u l=6u m=32 par=32")
    if v == "inW4_pcasW2":
        assert c.count("w=10u l=2u m=16 par=16") == 2
        c = c.replace("w=10u l=2u m=16 par=16", "w=10u l=2u m=32 par=32")
    return c

CORNERS = {  # name: (lib, temp, vdd)  ss105/tt27/ff-40 as in 069; ss-40 added
    "ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
    "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}

def follower_deck(name, v, corner, fnoi, mode, seed=None):
    lib, temp, vdd = CORNERS[corner]
    ks = 1.10 if v == "inW4_ks110" else 1.0
    mc = ".param sw_stat_mismatch=1\n.param sw_stat_global=0\n" if mode == "mc" else ""
    seedopt = f" seed={seed}" if seed else ""
    if mode == "noiseac":
        ctrl = (f"op\nprint v(out) i(vdd)\nac dec 20 10 100meg\n"
                f"wrdata {M}/raw/{name}_ac.txt frequency vm(out) vp(out)\n"
                f"noise v(out) Vin dec 20 1 100k\nsetplot noise1\n"
                f"wrdata {M}/raw/{name}.txt frequency onoise_spectrum\n")
    else:
        ctrl = "op\nprint v(out) i(vdd)\n"
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor={fnoi}
{mc}.lib {PDK}/sm141064.ngspice {lib}
.lib {PDK}/sm141064.ngspice res_{lib}
.options temp={temp}{seedopt}
{variant_core(v)}
Vdd vdd 0 {vdd}
Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=1u m=6 par=6
Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnb nb_cascn nxb 90k
Cnb nb_cascn 0 10p
Ipb pb_tail 0 {18.0*ks}u
Ipb2 pb_bias 0 {6.0*ks}u
Inb 0 pb_fold {11.75*ks}u
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Vin inp 0 1.65 ac 1
Xpga inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core
Cl out 0 3p
.control
{ctrl}.endc
.end
"""

def pga_deck(name, cf, vf, v):
    t = (REC / f"mission069_analog/decks/pga_swi03_swm10_{cf}_{vf}.spice").read_text()
    t = re.sub(r'write \S+raw', f'write {M}/raw/{name}.raw', t)
    t = t.replace(t.splitlines()[0], name, 1)
    if v == "inW4":
        assert t.count("w=10u l=2u m=24 par=24") == 2
        t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=96 par=96")
    if v == "inW8":
        t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=192 par=192")
    if v == "inW4_swi015":  # input chop switch 0.3->0.15u (DRC/matching unqualified)
        t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=96 par=96")
        assert t.count("w=0.3u l=0.5u") == 16  # pga_core + buf_core
        t = t.replace("w=0.3u l=0.5u", "w=0.15u l=0.5u")
    return t

jobs = []; meta = {}
VARIANTS = ("base", "inW4", "inW8", "inW4_ks110", "inW4_foldW2", "inW4_pcasW2")
for v in VARIANTS:
    for corner in CORNERS:
        n = f"noise_{v}_{corner}_f1"
        jobs.append((n, follower_deck(n, v, corner, 1, "noiseac"))); meta[n] = ("noise", v, corner, 1)
    n = f"noise_{v}_ss105_f0"
    jobs.append((n, follower_deck(n, v, "ss105", 0, "noiseac"))); meta[n] = ("noise", v, "ss105", 0)
for v in ("base", "inW4", "inW8"):
    for corner in ("tt27", "ss105"):
        for seed in range(201, 231):
            n = f"mc_{v}_{corner}_s{seed}"
            jobs.append((n, follower_deck(n, v, corner, 1, "mc", seed))); meta[n] = ("mc", v, corner, seed)
for v in ("swi03_base", "inW4", "inW8", "inW4_swi015"):
    for cf in ("ss105", "ffm40"):
        for vf in ("dc0", "dcp20", "dcm20"):
            n = f"pga_{v}_{cf}_{vf}"
            jobs.append((n, pga_deck(n, cf, vf, v))); meta[n] = ("pga", v, cf, vf)

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    if (M / f"logs/{name}.log").exists():  # cached rerun: analysis only
        return name, 1 if "could not find a valid modelname" in (M / f"logs/{name}.log").read_text() else 0
    r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                       capture_output=True, text=True, timeout=600)
    (M / f"logs/{name}.log").write_text(r.stdout + r.stderr)
    return name, r.returncode

with concurrent.futures.ThreadPoolExecutor(6) as ex:
    rcs = list(ex.map(run_one, jobs))
print("decks", len(jobs), "rc_nonzero", [x for x in rcs if x[1] != 0], "elapsed_s", round(time.time()-t0, 1), flush=True)

out = {"meta": dict(ngspice=NG, decks=len(jobs), elapsed_s=round(time.time()-t0, 1),
                    source069_sha256=hashlib.sha256(src069.encode()).hexdigest())}

# --- noise + follower AC ---
noise = {}
for n, (kind, v, corner, fnoi) in meta.items():
    if kind != "noise": continue
    a = np.loadtxt(M / f"raw/{n}.txt"); f, psd = a[:, 0], a[:, 3]**2
    def integ(f1, f2):
        m = (f >= f1) & (f <= f2); return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
    ac = np.loadtxt(M / f"raw/{n}_ac.txt"); fa, vm = ac[:, 0], ac[:, 4]  # wrdata x,y pairs
    pk = float(vm.max()); fpk = float(fa[int(np.argmax(vm))])
    below = fa[(fa > fpk) & (vm < pk / math.sqrt(2))]
    f3 = float(below[0]) if len(below) else None
    log = (M / f"logs/{n}.log").read_text()
    vo = re.search(r'v\(out\)\s*=\s*([-+.0-9eE]+)', log)
    idd = re.search(r'i\(vdd\)\s*=\s*([-+.0-9eE]+)', log)
    noise[n] = dict(variant=v, corner=corner, fnoicor=fnoi,
        uVrms_1_500=round(integ(1, 500), 3), uVrms_10_500=round(integ(10, 500), 3),
        nVrtHz_100Hz=round(float(np.interp(100, f, a[:, 3])) * 1e9, 1),
        nVrtHz_10kHz=round(float(np.interp(10000, f, a[:, 3])) * 1e9, 1),
        follower_peak_dB=round(20 * math.log10(pk), 2), f_peak_kHz=round(fpk / 1e3, 1),
        follower_f3dB_MHz=round(f3 / 1e6, 3) if f3 else None,
        vout_V=round(float(vo.group(1)), 5) if vo else None,
        idd_uA=round(abs(float(idd.group(1))) * 1e6, 1) if idd else None)
out["ota_noise_follower"] = noise
for k in sorted(noise): print(k, noise[k])

# --- MC offset ---
mc = {}
for v in ("base", "inW4", "inW8"):
    for corner in ("tt27", "ss105"):
        offs = []
        for seed in range(201, 231):
            log = (M / f"logs/mc_{v}_{corner}_s{seed}.log").read_text()
            m = re.search(r'v\(out\)\s*=\s*([-+.0-9eE]+)', log)
            if m: offs.append((float(m.group(1)) - 1.65) * 1e6)
        o = np.array(offs)
        mc[f"{v}_{corner}"] = dict(n=len(o), mean_uV=round(float(o.mean()), 1),
            sigma_uV=round(float(o.std(ddof=1)), 1), min_uV=round(float(o.min()), 1),
            max_uV=round(float(o.max()), 1),
            absmean_plus_3sigma_uV=round(abs(float(o.mean())) + 3 * float(o.std(ddof=1)), 1),
            offsets_uV=[round(float(x), 1) for x in o])
out["mc_offset_follower"] = mc
for k, val in mc.items(): print("MC", k, {kk: vv for kk, vv in val.items() if kk != "offsets_uV"})

# --- PGA tran (parser + metric identical to run069b) ---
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

pga = {}
for v in ("swi03_base", "inW4", "inW8", "inW4_swi015"):
    for cf in ("ss105", "ffm40"):
        st = {}
        if not (M / f"raw/pga_{v}_{cf}_dc0.raw").exists():
            pga[f"{v}_{cf}"] = dict(status="FAIL_NO_MODEL_BIN",
                detail="w=0.15u switch: ngspice 'could not find a valid modelname' (below GF180 model bin); see logs")
            print("PGA", v, cf, pga[f"{v}_{cf}"]); continue
        for vf in ("dc0", "dcp20", "dcm20"):
            dd = parse_raw(M / f"raw/pga_{v}_{cf}_{vf}.raw"); t, vv = dd["time"], dd["v(out)"]
            m = t >= 29.29687e-6
            st[vf] = dict(mean=float(np.mean(vv[m])), ripple=float((vv[m].max() - vv[m].min()) * 1e3),
                          idd=float(-np.mean(dd["i(vdd)"][m]) * 1e3))
        gp = (st["dcp20"]["mean"] - st["dc0"]["mean"]) / .02
        gm = (st["dcm20"]["mean"] - st["dc0"]["mean"]) / -.02
        pga[f"{v}_{cf}"] = dict(gain_avg=round((gp + gm) / 2, 4),
            gain_err_pct=round(((gp + gm) / 2 / -8 - 1) * 100, 3),
            asym_pct=round(abs(gp - gm) / 8 * 100, 3),
            offset_out_uV=round((st["dc0"]["mean"] - 1.45) * 1e6, 1),
            ripple_pp_mV=round(st["dcp20"]["ripple"], 2), idd_mA=round(st["dc0"]["idd"], 4))
out["pga_tran"] = pga
for k, val in pga.items(): print("PGA", k, val)

# --- SNDR20 budget arithmetic [E] on measured follower noise ---
budget_uV = 20e3 / math.sqrt(2) / 10**(85 / 20)  # 0.795 uVrms total input-ref
snd = {"budget_total_input_ref_uVrms_for_85dB_at_20mVpk": round(budget_uV, 3)}
for v in VARIANTS:
    nz = noise[f"noise_{v}_ss105_f1"]["uVrms_1_500"]
    nz0 = noise[f"noise_{v}_ss105_f0"]["uVrms_1_500"]
    snd[v] = dict(ss105_f1_uV=nz, ss105_f0_uV=nz0,
        sndr20_if_unchopped_input_ref_dB=round(20 * math.log10(20e3 / math.sqrt(2) / nz), 2),
        max_chop_residual_fraction_vs_budget=round(budget_uV / nz, 3),
        note="follower noise as input-ref proxy [E]; NOT system SNDR (ADC+PGA+loop excluded)")
out["sndr20_budget_E"] = snd
print("SNDR_E", json.dumps(snd, indent=1))
json.dump(out, open(M / "results/results085.json", "w"), indent=1)
print("DONE085 elapsed_s", round(time.time() - t0, 1))
