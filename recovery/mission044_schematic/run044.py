"""Mission044 schematic slice. Owner freezes: CM<=1.70 PMOS I_merge_GH
bulk=vss, keepout>=18.7k, dedicated chopped PGAx8.
(1) Integrated transistor chopped PGAx8: pga2 core (in24/L2 Itail144
branch22, tail48 fold16 ncasc12/L3 bulk=vss pmir12 pcas16) + verbatim
input-TG/branch/clamp chop switches. CT cap-feedback Cs16p/Cf2p + Rdc
sensitivity (DC-servo/pseudo-R noise arithmetic) AND resistive
R1=2k/Rf=16k/Cfb47p + chopped I-core buffer follower (fallback if cap
DC path fails noise). Vcm=1.45 (out 1.45+-0.16 <1.70 freeze).
Gain AC + chopped tran (DC +-20mV, step), noise = COMPUTED folding
estimate (fnoicor=1 PSD + measured A(f), chop folding, LPF, sampled
alias Fs819.2k) + resistor/buffer terms; NOT tran-noise (labelled).
(2) PSRR@fchop bias-filter improvement, integrated OTA bulk=vss
follower CM1.65: RC filters on pb_tail/pb_fold/nb_cascn/pb_bias/
trim gates, Cnb sweep. AC/OP + D-nominal + slew check on best.
(3) Hot-cal trim MC bulk=vss ff/ss (cal ff105/ss105, LSB/target from
043 bulk_vss nominal, seeds101-111, gate |mean|+3sd<=500, max<=500).
No spec weakening, preserve FAILs. No zip/push (parent)."""
import pathlib, json, math, re, shutil, subprocess, sys, time, concurrent.futures
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M44 = B / "mission044_schematic"
sys.path.insert(0, str(B / "mission043_schematic"))
import run043 as M43
R = M43.R; PDK = R.PDK; CORN = R.CORN
M43.M43 = M44  # custom_run/hdr write under mission044
p = dict(M43.M41.BASE); p.update(M43.M41.CANDS["I_merge_GH"])
R.PARAMS.clear(); R.PARAMS.update(p); R.PARAMS["cm"] = 1.65
ORIG_OTA = M43.ORIG_OTA
SEEDS = list(range(101, 112))
FCHOP = 1 / 2.441406e-6; FS = 819200.0
kB = 1.380649e-23

def ota_bulk_vss():
    t = ORIG_OTA()
    t = t.replace("Xmnc1 na nb_cascn nd1c nd1c", "Xmnc1 na nb_cascn nd1c vss")
    t = t.replace("Xmnc2 out nb_cascn nd2c nd2c", "Xmnc2 out nb_cascn nd2c vss")
    assert "nd1c vss" in t and "nd2c vss" in t
    return t
R.ota_sub = ota_bulk_vss

def _run_all_2(names, label):
    print(f"[{label}] {len(names)} decks (2-parallel)", flush=True)
    with concurrent.futures.ThreadPoolExecutor(2) as e:
        out = list(e.map(R.run_one, names))
    bad = [(n, rc) for n, rc, _ in out if rc != 0]
    print(f"[{label}] {[(n, s) for n, _, s in out]} bad={bad}", flush=True)
    return bad
R.run_all = _run_all_2

def save(name, obj):
    (M44 / name).write_text(json.dumps(obj, indent=1)); print("saved", name, flush=True)

def run_decks(sub, decks, timeout=900):
    """Resumable: skip if raw+log exist and raw>1k (op decks: log only)."""
    d = M44 / sub
    for s in ("decks", "logs", "raw"):
        (d / s).mkdir(parents=True, exist_ok=True)
    for n, t in decks.items():
        (d / "decks" / f"{n}.spice").write_text(t)
    ng = shutil.which("ngspice") or str(pathlib.Path.home() / "workspace/tools/ngspice/bin/ngspice")
    def one(n):
        raw = d / "raw" / f"{n}.raw"; log = d / "logs" / f"{n}.log"
        if log.exists() and (raw.exists() and raw.stat().st_size > 1000):
            return n, 0, "cached"
        if n.startswith("op") and log.exists() and "xmp1" in log.read_text(errors="ignore"):
            return n, 0, "cached"
        t0 = time.time()
        try:
            r = subprocess.run([ng, "-b", str(d / "decks" / f"{n}.spice")],
                               capture_output=True, text=True, timeout=timeout)
            log.write_text(r.stdout + r.stderr)
            return n, r.returncode, f"{time.time()-t0:.0f}s"
        except subprocess.TimeoutExpired:
            return n, -99, "TIMEOUT"
    with concurrent.futures.ThreadPoolExecutor(2) as e:
        out = list(e.map(one, list(decks)))
    print(sub, out, flush=True)
    return d, [(n, rc) for n, rc, _ in out if rc != 0]

logv = M43.logv; margins_from = M43.margins_from
noise_psd_at = M43.noise_psd_at; hdr = M43.hdr; bias_base = M43.bias_base
DEV_CORE = M43.DEV_CORE

def ill(fx, y, f):
    return np.exp(np.interp(np.log(np.maximum(f, fx[0])), np.log(fx),
                            np.log(np.maximum(y, 1e-30))))

def fold_general(noise_raw, ac_raw, beta_fn, gain0=8.0,
                 lpf_fc_list=(None, 100e3, 50e3, 20e3)):
    """Chopped folding + LPF + sampled alias. beta_fn(f)->complex beta.
    Input-referred to PGA input (divide output noise by gain0)."""
    dn = R.parse_raw(noise_raw); fx = dn["frequency"].real
    psd = np.abs(dn["inoise_spectrum"]) ** 2
    da = R.parse_raw(ac_raw); fa = da["frequency"].real
    H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000),
                                  np.logspace(3, math.log10(60e6), 20000)]))
    Sch = np.zeros_like(f)
    for n in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * n * n)
        Sch += w * ill(fx, psd, np.abs(f - n * FCHOP)) + w * ill(fx, psd, f + n * FCHOP)
    Ar = np.interp(np.log(f), np.log(fa), A.real); Ai = np.interp(np.log(f), np.log(fa), A.imag)
    Ac = Ar + 1j * Ai; beta = beta_fn(f)
    Hc = Ac / (1 + beta * Ac)  # noise gain transfer (out per input-ref noise)
    s100 = float(ill(fx, psd, np.array([100.0]))[0]); s100k = float(ill(fx, psd, np.array([1e5]))[0])
    K = (s100 - s100k) / (1 / 100 - 1 / 1e5); Sth = s100k - K / 1e5
    out = dict(psd_100Hz_nV=round(math.sqrt(s100) * 1e9, 2),
               psd_fchop_nV=round(math.sqrt(float(ill(fx, psd, np.array([FCHOP]))[0])) * 1e9, 2),
               Sth_nV=round(math.sqrt(max(Sth, 0)) * 1e9, 2),
               flicker_corner_kHz=round(K / Sth / 1e3, 1) if Sth > 0 else None, lpf={})
    fb = np.linspace(10, 500, 491)
    for fc in lpf_fc_list:
        Hlpf2 = np.ones_like(f) if fc is None else 1.0 / (1.0 + (f / fc) ** 2)
        Scont = Sch * np.abs(Hc) ** 2 * Hlpf2
        m = (f >= 10) & (f <= 500)
        cont = float(math.sqrt(np.trapz(Scont[m], f[m])) / gain0 * 1e6)
        Ss = np.zeros_like(fb); Sa = np.zeros_like(fb)
        for k in range(80):
            for fk in ([fb + k * FS] if k == 0 else [fb + k * FS, np.abs(fb - k * FS)]):
                Ss += ill(f, Scont, np.maximum(fk, 1.0))
                Sa += ill(f, Scont, np.maximum(fk, 1.0)) * np.abs(np.sinc(fk * 534e-9)) ** 2
        samp = float(math.sqrt(np.trapz(Ss, fb)) / gain0 * 1e6)
        aper = float(math.sqrt(np.trapz(Sa, fb)) / gain0 * 1e6)
        lab = "none" if fc is None else f"{fc/1e3:g}kHz"
        out["lpf"][lab] = dict(cont_uV=round(cont, 4), sampled_instant_uV=round(samp, 4),
                               sampled_aperture534_uV=round(aper, 4),
                               SNDR20_sampled_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (samp * 1e-6)), 2))
    return out

def alias_integral(Scont_f, f, fc):
    """Sampled-instant in-band (10-500) rms from output PSD array Scont_f(f)."""
    Hlpf2 = np.ones_like(f) if fc is None else 1.0 / (1.0 + (f / fc) ** 2)
    S = Scont_f * Hlpf2
    fb = np.linspace(10, 500, 491); Ss = np.zeros_like(fb)
    for k in range(80):
        for fk in ([fb + k * FS] if k == 0 else [fb + k * FS, np.abs(fb - k * FS)]):
            Ss += ill(f, S, np.maximum(fk, 1.0))
    return float(math.sqrt(np.trapz(Ss, fb)))

# ---------------- PGA subckts ----------------
CHOP_SW = """* chop switches/clamps verbatim topology/sizes from core125 ota_chop (mission034 A)
Xswi1n inp chop g1 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi1p inp chop_b g1 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi2n inn chop_b g1 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi2p inn chop g1 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi3n inn chop g2 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi3p inn chop_b g2 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi4n inp chop_b g2 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi4p inp chop g2 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Rnf1 nd1a nd1b 0.01
Rnf2 nd2a nd2b 0.01
Xswm1n nd1a chbr nd1c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm2n nd1a chbr_b nd2c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm3n nd2a chbr nd2c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm4n nd2a chbr_b nd1c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xcla0 nd1a nd1a cla0 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcla1 cla0 cla0 vss vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xclb0 nd2a nd2a clb0 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xclb1 clb0 clb0 vss vss nfet_03v3 w=10u l=0.5u m=1 par=1
"""

def pga_sub(name="pga_core", tail=48, inn=24, fold=16, ncasc=12, pmir=12, pcas=16):
    return f""".subckt {name} inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=1u m={tail} par={tail}
Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=2u m={inn} par={inn}
Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=2u m={inn} par={inn}
Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=6u m={fold} par={fold}
Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=6u m={fold} par={fold}
Xmnc1 na nb_cascn nd1c vss nfet_03v3 w=10u l=3u m={ncasc} par={ncasc}
Xmnc2 out nb_cascn nd2c vss nfet_03v3 w=10u l=3u m={ncasc} par={ncasc}
Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m={pmir} par={pmir}
Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m={pmir} par={pmir}
Xmpc1 na na nb nb pfet_03v3 w=10u l=2u m={pcas} par={pcas}
Xmpc2 out na no no pfet_03v3 w=10u l=2u m={pcas} par={pcas}
{CHOP_SW}.ends {name}
"""

def chop_src(vdd, tran=False):
    if not tran:
        return f"Vchop chop 0 {vdd}\nVchopb chop_b 0 0\nVchbr chbr 0 1.6\nVchbrb chbr_b 0 0\n"
    # PULSE approx of D-deck PWL timing (period 2.441406us, non-overlap)
    return (f"Vchop chop 0 PULSE({vdd} 0 1.162703u 30n 30n 1.188703u 2.441406u)\n"
            f"Vchopb chop_b 0 PULSE(0 {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)\n"
            f"Vchbr chbr 0 PULSE(1.6 0 1.239203u 2n 2n 1.200203u 2.441406u)\n"
            f"Vchbrb chbr_b 0 PULSE(0 1.6 1.246203u 2n 2n 1.193203u 2.441406u)\n")

PGA_BIAS = lambda: bias_base(diode_m=6, ipb_u=18.0, inb_u=11.75, fold_diode_m=2)
BUF_BIAS = lambda: bias_base(diode_m=3, ipb_u=9.0, inb_u=11.5, fold_diode_m=2)
# buffer bias nodes renamed to avoid clash with PGA bias
def buf_bias():
    s = BUF_BIAS()
    for a, b in (("pb_tail", "bpb_tail"), ("pb_bias", "bpb_bias"), ("pb_fold", "bpb_fold"),
                 ("nb_cascn", "bnb_cascn"), ("nxb", "bnxb"),
                 ("Xmbpr", "Xbmbpr"), ("Xmbbias", "Xbmbbias"), ("Xmbnr", "Xbmbnr"),
                 ("Xsrcnb", "Xbsrcnb"), ("Xdnb", "Xbdnb"), ("Rnb", "Rbnb"), ("Cnb", "Cbnb"),
                 ("Ipb2", "Ibpb2"), ("Ipb", "Ibpb"), ("Inb", "Ibnb")):
        s = s.replace(a, b)
    return s

def pga_deck(name, corner, kind, variant="resbuf", rdc="10G", vin_dc=1.45, tran_vin=None):
    h, vdd = hdr(name, corner, fnoicor=(kind == "noise"))
    sub = pga_sub()
    if variant == "resbuf":
        sub += pga_sub("buf_core", tail=24, inn=8, fold=8, ncasc=6, pmir=6, pcas=8)
    bias = PGA_BIAS() + (buf_bias() if variant == "resbuf" else "")
    prints = "\n".join("print " + " ".join(f"@m.xpga.{d}.m0[{q}]" for q in ("id", "vgs", "vds", "vth", "gm"))
                       for d in DEV_CORE)
    if variant == "follower":
        body = f"Vin inp 0 DC 1.45 AC 1\nXpga inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core\nCl out 0 3p\n"
        ana = ".noise v(out) Vin dec 20 10 100meg" if kind == "noise" else ".ac dec 50 1 500meg"
        wr = (f"setplot noise1\nwrite {M44}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum"
              if kind == "noise" else f"write {M44}/pga/raw/{name}.raw v(out) v(inp)")
    elif variant == "cap":
        body = (f"Vcm inp 0 1.45\nVin vin 0 DC {vin_dc} AC 1\nCs vin inn 16p\nCf out inn 2p\n"
                f"Rdc out inn {rdc}\nXpga inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core\nCl out 0 3p\n")
        ana = ".noise v(out) Vin dec 20 1 100meg" if kind == "noise" else ".ac dec 50 1 500meg"
        wr = (f"setplot noise1\nwrite {M44}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum"
              if kind == "noise" else f"write {M44}/pga/raw/{name}.raw v(out) v(vin) v(inn)")
    elif variant == "resbuf":
        body = (f"Vcm inp 0 1.45\nVin vin 0 DC {vin_dc} AC 1\nR1 vin inn 2k\nRf out inn 16k\nCfb out inn 47p\n"
                f"Xpga inp inn mid vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core\n"
                f"Xbuf mid out out vdd 0 bpb_tail bpb_fold bnb_cascn chop chop_b chbr chbr_b bnd1c bnd2c buf_core\nCl out 0 3p\n")
        ana = ".noise v(out) Vin dec 20 1 100meg" if kind == "noise" else ".ac dec 50 1 500meg"
        wr = (f"setplot noise1\nwrite {M44}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum"
              if kind == "noise" else f"write {M44}/pga/raw/{name}.raw v(out) v(vin) v(inn) v(mid)")
    if kind == "tran":
        body = body.replace(f"Vin vin 0 DC {vin_dc} AC 1", f"Vin vin 0 {tran_vin}")
        ana = ".tran 1n 73.2418u 0 2n uic"
        wr = f"write {M44}/pga/raw/{name}.raw i(vdd) v(out) v(vin) v(inn) v(xpga.nd1a) v(xpga.nd2a)" + \
             (" v(mid)" if variant == "resbuf" else "")
        ic = ".ic v(out)=1.45 v(inn)=1.45 v(xpga.g1)=1.45 v(xpga.g2)=1.45" + \
             (" v(mid)=1.45 v(xbuf.g1)=1.45 v(xbuf.g2)=1.45" if variant == "resbuf" else "") + "\n"
        return (h + sub + f"Vdd vdd 0 {vdd}\n" + bias + chop_src(vdd, tran=True) + body + ic +
                f"{ana}\n.control\nrun\nset filetype=ascii\n{wr}\n.endc\n.end\n")
    return (h + sub + f"Vdd vdd 0 {vdd}\n" + bias + chop_src(vdd) + body +
            f"{ana}\n.control\nop\nprint i(vdd) v(out) v(pb_tail) v(pb_fold) v(nb_cascn) v(xpga.nt) v(xpga.nd1a) v(xpga.na) v(xpga.nb) v(xpga.no)\n"
            f"{prints}\nrun\nset filetype=ascii\n{wr}\n.endc\n.end\n")

def gain_at(d, name, src="v(vin)"):
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); f = dd["frequency"].real
    G = dd["v(out)"] / dd[src]
    g = {f"{fq:g}Hz": round(float(abs(G[np.argmin(abs(f - fq))])), 4)
         for fq in (1, 2, 5, 10, 100, 500, 10000, 100000, 409600, 1e6)}
    g0 = abs(G[np.argmin(abs(f - 500))])
    pk = float(np.max(np.abs(G[(f > 500) & (f < 5e6)])) / g0)
    bw = None
    for i in range(len(f) - 1):
        if f[i] > 500 and abs(G[i]) >= g0 / math.sqrt(2) >= abs(G[i + 1]):
            bw = float(f[i]); break
    return dict(gain_by_freq=g, gain_500Hz=round(float(g0), 4),
                gain_err_pct_vs8=round((float(g0) / 8 - 1) * 100, 3),
                peaking_dB_500Hz_5MHz=round(20 * math.log10(pk), 3), bw_3dB_Hz=bw)

def tran_stats(d, name, t_start_us=48.82812):
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); t, v = dd["time"], dd["v(out)"]
    m = t >= t_start_us * 1e-6  # last 10 chop periods
    # per-period means
    per = 2.441406e-6; means = []
    for k in range(10):
        mm = (t >= (t_start_us * 1e-6 + k * per)) & (t < (t_start_us * 1e-6 + (k + 1) * per))
        if mm.sum() > 10:
            means.append(float(np.mean(v[mm])))
    return dict(mean_out_V=round(float(np.mean(v[m])), 6),
                period_means_V=[round(x, 6) for x in means],
                ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 3),
                ripple_rms_mV=round(float(np.std(v[m])) * 1000, 4),
                nd_max_V=round(float(max(np.max(dd["v(xpga.nd1a)"]), np.max(dd["v(xpga.nd2a)"]))), 3),
                nd_min_V=round(float(min(np.min(dd["v(xpga.nd1a)"]), np.min(dd["v(xpga.nd2a)"]))), 3),
                idd_mA=round(float(-np.mean(dd["i(vdd)"][m])) * 1000, 4))

def phase_pga():
    decks = {}
    for corner in ("ss105", "tt27", "ff105"):
        for kind in ("ac", "noise"):
            decks[f"pgafol_{corner}_{kind}"] = pga_deck(f"pgafol_{corner}_{kind}", corner, kind, "follower")
            decks[f"pgaresbuf_{corner}_{kind}"] = pga_deck(f"pgaresbuf_{corner}_{kind}", corner, kind, "resbuf")
    for rdc in ("100MEG", "10G", "1T"):
        for kind in ("ac", "noise"):
            n = f"pgacap_rdc{rdc.lower()}_ss105_{kind}"
            decks[n] = pga_deck(n, "ss105", kind, "cap", rdc=rdc)
    decks["pgacap_rdc10g_tt27_ac"] = pga_deck("pgacap_rdc10g_tt27_ac", "tt27", "ac", "cap", rdc="10G")
    # buffer-only follower (I core sizes) ss105 for buffer noise term
    h, vdd = hdr("buffol_ss105_noise", "ss105", fnoicor=True)
    decks["buffol_ss105_noise"] = (h + pga_sub("buf_core", 24, 8, 8, 6, 6, 8) + f"Vdd vdd 0 {vdd}\n" +
        BUF_BIAS() + chop_src(vdd) +
        "Vin inp 0 DC 1.45 AC 1\nXbuf inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c buf_core\nCl out 0 3p\n"
        ".noise v(out) Vin dec 20 10 100meg\n.control\nop\nprint i(vdd) v(out)\nrun\nset filetype=ascii\n"
        f"setplot noise1\nwrite {M44}/pga/raw/buffol_ss105_noise.raw onoise_spectrum inoise_spectrum\n.endc\n.end\n")
    h, vdd = hdr("buffol_ss105_ac", "ss105")
    decks["buffol_ss105_ac"] = decks["buffol_ss105_noise"].replace("buffol_ss105_noise", "buffol_ss105_ac") \
        .replace(".noise v(out) Vin dec 20 10 100meg", ".ac dec 50 1 500meg") \
        .replace("setplot noise1\nwrite " + str(M44) + "/pga/raw/buffol_ss105_ac.raw onoise_spectrum inoise_spectrum",
                 "write " + str(M44) + "/pga/raw/buffol_ss105_ac.raw v(out) v(inp)")
    # chopped tran: resbuf DC 0/+20/-20mV, step; cap DC +20mV
    for lab, vin in (("dc0", "1.45"), ("dcp20", "1.47"), ("dcm20", "1.43")):
        n = f"pgaresbuf_ss105_tran_{lab}"
        decks[n] = pga_deck(n, "ss105", "tran", "resbuf", tran_vin=vin)
    decks["pgaresbuf_ss105_tran_step"] = pga_deck("pgaresbuf_ss105_tran_step", "ss105", "tran", "resbuf",
                                                  tran_vin="PWL(0 1.45 36.62109u 1.45 36.63109u 1.47 73.2418u 1.47)")
    decks["pgacap_ss105_tran_dcp20"] = pga_deck("pgacap_ss105_tran_dcp20", "ss105", "tran", "cap",
                                                rdc="10G", tran_vin="1.47")
    decks["pgacap_ss105_tran_dc0"] = pga_deck("pgacap_ss105_tran_dc0", "ss105", "tran", "cap",
                                              rdc="10G", tran_vin="1.45")
    import os
    if os.environ.get("SKIP_TRAN"):
        decks = {k: v for k, v in decks.items() if "_tran_" not in k}
    d, bad = run_decks("pga", decks)
    out = dict(bad=bad, follower={}, resbuf={}, cap={}, tran={})
    for corner in ("ss105", "tt27", "ff105"):
        v = logv(d, f"pgafol_{corner}_ac"); marg, gm, ids = margins_from(v, DEV_CORE, prefix="m.xpga.")
        beta_cap = lambda f: np.full_like(f, 1/9, dtype=complex)
        def beta_res(f, R1=2000.0, Rf=16000.0, Cfb=47e-12):
            Zf = Rf / (1 + 1j * 2 * math.pi * f * Rf * Cfb)
            return R1 / (R1 + Zf)
        out["follower"][corner] = dict(
            idd_mA=round(-v["i(vdd)"] * 1000, 4), power_mW=round(-v["i(vdd)"] * CORN[corner][3] * 1000, 4),
            margins_mV=marg, min_margin_mV=min(marg.values()), min_dev=min(marg, key=marg.get),
            gm_uS=gm, id_uA=ids, ac=M43.ac_from_raw(d / "raw" / f"pgafol_{corner}_ac.raw"),
            fold_cap_beta1_9=fold_general(d / "raw" / f"pgafol_{corner}_noise.raw",
                                          d / "raw" / f"pgafol_{corner}_ac.raw", beta_cap),
            fold_res_beta_cfb=fold_general(d / "raw" / f"pgafol_{corner}_noise.raw",
                                           d / "raw" / f"pgafol_{corner}_ac.raw", beta_res))
        print("PGAFOL", corner, out["follower"][corner]["idd_mA"], out["follower"][corner]["ac"],
              "Sth", out["follower"][corner]["fold_cap_beta1_9"]["Sth_nV"],
              {k: (x["sampled_instant_uV"], x["SNDR20_sampled_dB"])
               for k, x in out["follower"][corner]["fold_cap_beta1_9"]["lpf"].items()},
              "res", {k: (x["sampled_instant_uV"], x["SNDR20_sampled_dB"])
                      for k, x in out["follower"][corner]["fold_res_beta_cfb"]["lpf"].items()}, flush=True)
        v2 = logv(d, f"pgaresbuf_{corner}_ac")
        out["resbuf"][corner] = dict(idd_mA=round(-v2["i(vdd)"] * 1000, 4),
                                     power_mW=round(-v2["i(vdd)"] * CORN[corner][3] * 1000, 4),
                                     vout=round(v2["v(out)"], 4),
                                     gain=gain_at(d, f"pgaresbuf_{corner}_ac"),
                                     onoise_psd_unchopped=noise_psd_at(d / "raw" / f"pgaresbuf_{corner}_noise.raw"))
        print("RESBUF", corner, out["resbuf"][corner], flush=True)
    for rdc in ("100meg", "10g", "1t"):
        n = f"pgacap_rdc{rdc}_ss105_ac"; v = logv(d, n)
        out["cap"][rdc] = dict(idd_mA=round(-v["i(vdd)"] * 1000, 4), vout=round(v["v(out)"], 4),
                               gain=gain_at(d, n),
                               onoise_psd_unchopped=noise_psd_at(d / "raw" / f"pgacap_rdc{rdc}_ss105_noise.raw",
                                                                 freqs=(10, 100, 500, 10000, 409600)))
        print("CAP", rdc, out["cap"][rdc], flush=True)
    out["cap"]["10g_tt27_gain"] = gain_at(d, "pgacap_rdc10g_tt27_ac")
    import os
    if not os.environ.get("SKIP_TRAN"):
        for n in ("pgaresbuf_ss105_tran_dc0", "pgaresbuf_ss105_tran_dcp20", "pgaresbuf_ss105_tran_dcm20",
                  "pgacap_ss105_tran_dc0", "pgacap_ss105_tran_dcp20"):
            out["tran"][n] = tran_stats(d, n); print("TRAN", n, out["tran"][n], flush=True)
    # step settle by period means
    import os
    if os.environ.get("SKIP_TRAN"):
        out["tran"]["status"] = "NOT_RUN_YET"
        dd = None
    else:
        dd = R.parse_raw(d / "raw" / "pgaresbuf_ss105_tran_step.raw")
    if dd is not None:
        t, vv = dd["time"], dd["v(out)"]
        per = 2.441406e-6; pm = []
        for k in range(30):
            mm = (t >= k * per) & (t < (k + 1) * per)
            pm.append(round(float(np.mean(vv[mm])), 6) if mm.sum() > 10 else None)
        out["tran"]["resbuf_step_period_means_V"] = pm
        out["tran"]["resbuf_step_note"] = "step at 36.62us = period15 start; final mean from dcp20 deck"
        print("STEP period means", pm, flush=True)
    # ---- noise budget assembly ss105 (estimate, labelled) ----
    T = 378.15
    # resistor noise: R1 referred 4kTR1, Rf referred 4kTRf/64, shaped by
    # |Hsig(f)/8|^2 approx via Cfb pole + LPF, alias integral
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, 7.7, 20000)]))
    Hnorm2 = 1.0 / (1.0 + (f / (1 / (2 * math.pi * 16000 * 47e-12))) ** 2)
    res_psd_ref = (4 * kB * T * 2000 + 4 * kB * T * 16000 / 64) * Hnorm2
    # buffer chopped noise: fold buffer PSD, transfer |Hbuf|^2, referred /8
    dn = R.parse_raw(d / "raw" / "buffol_ss105_noise.raw"); fx = dn["frequency"].real
    psd_b = np.abs(dn["onoise_spectrum"]) ** 2  # fold output PSD directly
    Sch_b = np.zeros_like(f)
    for nn in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * nn * nn)
        Sch_b += w * ill(fx, psd_b, np.abs(f - nn * FCHOP)) + w * ill(fx, psd_b, f + nn * FCHOP)
    buf_psd_out = Sch_b
    budget = {}
    for fc in (None, 100e3, 50e3, 20e3):
        lab = "none" if fc is None else f"{fc/1e3:g}kHz"
        ota_uV = out["follower"]["ss105"]["fold_res_beta_cfb"]["lpf"][lab]["sampled_instant_uV"]
        res_uV = alias_integral(res_psd_ref, f, fc) * 1e6
        buf_uV = alias_integral(buf_psd_out, f, fc) / 8 * 1e6
        tot = math.sqrt(ota_uV ** 2 + res_uV ** 2 + buf_uV ** 2)
        budget[lab] = dict(ota_uV=round(ota_uV, 4), resistor_uV=round(res_uV, 4),
                           buffer_uV=round(buf_uV, 4), total_uV=round(tot, 4),
                           SNDR20_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2),
                           margin_to_0p795uV_pct=round((1 - tot / 0.795) * 100, 1))
    out["noise_budget_ss105_resbuf_estimate"] = budget
    print("BUDGET resbuf ss105", json.dumps(budget, indent=1), flush=True)
    # cap variant budget: OTA fold only + Rdc noise isolation from onoise PSD diff
    capb = {}
    for fc in (None, 100e3, 50e3, 20e3):
        lab = "none" if fc is None else f"{fc/1e3:g}kHz"
        ota_uV = out["follower"]["ss105"]["fold_cap_beta1_9"]["lpf"][lab]["sampled_instant_uV"]
        capb[lab] = dict(ota_only_uV=round(ota_uV, 4),
                         SNDR20_ota_only_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (ota_uV * 1e-6)), 2))
    out["noise_budget_ss105_cap_ota_only"] = capb
    # DC servo / pseudo-R arithmetic
    out["dc_path_arithmetic"] = dict(
        rdc_corner_Hz={r: round(1 / (2 * math.pi * R_ * 2e-12), 4)
                       for r, R_ in (("100M", 1e8), ("10G", 1e10), ("1T", 1e12))},
        rdc_noise_referred_nV={f"{r}@{fq}Hz": round(math.sqrt(4 * kB * T / R_) / (2 * math.pi * fq * 16e-12) / 8 * 1e9, 2)
                               for r, R_ in (("100M", 1e8), ("10G", 1e10), ("1T", 1e12)) for fq in (10, 100, 500)},
        rdc_noise_integrated_referred_uV={r: round(math.sqrt(4 * kB * T / R_) / (2 * math.pi * 16e-12) / 8
            * math.sqrt(1/10 - 1/500) * 1e6, 4) for r, R_ in (("100M", 1e8), ("10G", 1e10), ("1T", 1e12))},
        servo_gm_for_Cint20p_fc2Hz_pS=round(2 * math.pi * 2 * 20e-12 / 9 * 1e12, 2),
        servo_Cint_for_gm1uS_fc2Hz_nF=round(9 * 1e-6 / (2 * math.pi * 2) * 1e9, 1),
        servo_en_thermal_at_gm28pS_uV=round(math.sqrt(4 * kB * T / 28e-12) * 1e6, 2),
        req_total_uV_20mV_85dB=round(0.020 / math.sqrt(2) / 10 ** (85 / 20) * 1e6, 4),
        lpf_ktc_inband_referred_nV={f"C{c}p": round(math.sqrt(kB * T / (c * 1e-12)) / 8 / math.sqrt(819.2) * 1e9, 1)
                                    for c in (100, 1000)})
    save("results_pga.json", out)
    return out

# ---------------- PSRR bias filter ----------------
ORIG_BIAS = R.bias_and_trim
def bias_variant(corner, code, variant, vdd_src=None):
    s = ORIG_BIAS(corner, code, vdd_src=vdd_src)
    def rep(a, b):
        nonlocal s
        assert a in s, (variant, a)
        s = s.replace(a, b)
    if variant == "base":
        pass
    elif variant == "cnb100":
        rep("Cnb nb_cascn 0 10.0p", "Cnb nb_cascn 0 100p")
    elif variant in ("tailRC", "foldRC", "nbRC", "allRC", "allRC50", "allRC500k", "allRC_trim"):
        cap = "50p" if variant == "allRC50" else "20p"
        res = "500k" if variant == "allRC500k" else "100k"
        if variant in ("tailRC", "allRC", "allRC50", "allRC500k", "allRC_trim"):
            rep("Xmbpr pb_tail pb_tail vdd vdd", "Xmbpr pb_tail_d pb_tail_d vdd vdd")
            rep("Ipb pb_tail 0", "Ipb pb_tail_d 0")
            s += f"Rftail pb_tail_d pb_tail {res}\nCftail pb_tail vdd {cap}\n"
        if variant in ("foldRC", "allRC", "allRC50", "allRC500k", "allRC_trim"):
            rep("Xmbnr pb_fold pb_fold 0 0", "Xmbnr pb_fold_d pb_fold_d 0 0")
            rep("Inb 0 pb_fold", "Inb 0 pb_fold_d")
            s += f"Rffold pb_fold_d pb_fold {res}\nCffold pb_fold 0 {cap}\n"
        if variant in ("nbRC", "allRC", "allRC50", "allRC500k", "allRC_trim"):
            rep("Xsrcnb nb_cascn pb_bias vdd vdd", "Xsrcnb nb_gen pb_bias vdd vdd")
            rep("Rnb nb_cascn nxb 90k", "Rnb nb_gen nxb 90k")
            rep("Cnb nb_cascn 0 10.0p", "Cnb nb_gen 0 10.0p")
            s += f"Rfnb nb_gen nb_cascn {res}\nCfnb nb_cascn 0 {cap}\n"
        if variant == "allRC_trim":
            rep("Xmbbias pb_bias pb_bias vdd vdd", "Xmbbias pb_bias_d pb_bias_d vdd vdd")
            rep("Ipb2 pb_bias 0", "Ipb2 pb_bias_d 0")
            s += f"Rfbias pb_bias_d pb_bias {res}\nCfbias pb_bias vdd {cap}\n"
            rep("Xtrimref vdd 0 pb_trim_p nb_trim_i", "Xtrimref vdd 0 pb_trim_d nb_trim_d")
            rep("Xgen vdd 0 vref_bg nb_trim_i", "Xgen vdd 0 vref_bg nb_trim_d")
            # trim DAC gate node pb_trim_p: in Xtrim line
            rep("Xtrim vdd 0 nd1c nd2c pb_trim_p", "Xtrim vdd 0 nd1c nd2c pb_trim_p")
            s += (f"Rftrim pb_trim_d pb_trim_p {res}\nCftrim pb_trim_p vdd {cap}\n"
                  f"Rfnbtrim nb_trim_d nb_trim_i {res}\nCfnbtrim nb_trim_i 0 {cap}\n")
    else:
        raise ValueError(variant)
    return s

def psrr_deck(name, corner, variant, kind="psrr"):
    lib, reslib, temp, vdd = CORN[corner]
    h = (f"{name}\n.include {PDK}/design.ngspice\n.lib {PDK}/sm141064.ngspice {lib}\n"
         f".lib {PDK}/sm141064.ngspice {reslib}\n.options temp={temp}\n"
         f"{R.ota_sub()}\n{R.TRIM_REF}\n{R.TRIM_DAC}\n{R.gen_sub(corner)}\n")
    if kind == "psrr":
        bias = bias_variant(corner, 0, variant, vdd_src=f"Vdd vdd 0 DC {vdd} AC 1")
        body = "Vin inp 0 DC 1.65 AC 0\n"
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M44}/psrr/raw/{name}.raw v(out) v(vdd) v(inp) v(pb_tail) v(pb_fold) v(nb_cascn)"
    elif kind == "ac":
        bias = bias_variant(corner, 0, variant)
        body = "Vin inp 0 DC 1.65 AC 1\n"
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M44}/psrr/raw/{name}.raw v(out) v(inp)"
    elif kind == "op":
        bias = bias_variant(corner, 0, variant)
        body = "Vin inp 0 DC 1.65\n"
        ana = ""
        wr = ""
    prints = "\n".join("print " + " ".join(f"@m.xota.{d}.m0[{q}]" for q in ("id", "vgs", "vds", "vth", "gm"))
                       for d in R.DEVICES)
    ctrl = f"op\nprint i(vdd) v(out) v(inp) v(pb_tail) v(pb_bias) v(pb_fold) v(nb_cascn) v(nb_trim_i) v(pb_trim_p)\n{prints}\n"
    if ana:
        ctrl += f"run\nset filetype=ascii\n{wr}\n"
    return (h + bias + body +
            f"Vchop chop 0 {vdd}\nVchopb chop_b 0 0\nVchbr chbr 0 1.6\nVchbrb chbr_b 0 0\n"
            "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop\n"
            f"Cl out 0 3p\n{ana}\n.control\n{ctrl}.endc\n.end\n")

def phase_psrr():
    variants = ("base", "cnb100", "tailRC", "foldRC", "nbRC", "allRC", "allRC50", "allRC500k", "allRC_trim")
    decks = {}
    for var in variants:
        decks[f"psrr_{var}_ss105"] = psrr_deck(f"psrr_{var}_ss105", "ss105", var, "psrr")
        decks[f"ac_{var}_ss105"] = psrr_deck(f"ac_{var}_ss105", "ss105", var, "ac")
    for var in ("base", "allRC", "allRC_trim"):
        for corner in ("tt27", "ff105"):
            decks[f"psrr_{var}_{corner}"] = psrr_deck(f"psrr_{var}_{corner}", corner, var, "psrr")
    d, bad = run_decks("psrr", decks)
    out = dict(bad=bad, variants={})
    for var in variants:
        row = {}
        for corner in (["ss105", "tt27", "ff105"] if var in ("base", "allRC", "allRC_trim") else ["ss105"]):
            dd = R.parse_raw(d / "raw" / f"psrr_{var}_{corner}.raw")
            f = dd["frequency"].real
            y = -20 * np.log10(np.abs(dd["v(out)"] / dd["v(vdd)"]))
            row[corner] = {f"{fq:g}Hz": round(R.at_freq(f, y, fq), 1)
                           for fq in (10, 100, 500, 10000, 100000, 409600, 1e6)}
            # bias node ripple transfer at fchop
            for node in ("v(pb_tail)", "v(pb_fold)", "v(nb_cascn)"):
                if node in dd:
                    row[corner][node + "_transfer_dB_fchop"] = round(
                        float(20 * np.log10(abs(dd[node][np.argmin(abs(f - 409600))]))), 1)
        v = logv(d, f"psrr_{var}_ss105")
        marg, gm, ids = margins_from(v, R.DEVICES, prefix="m.xota.")
        row["op_ss105"] = dict(idd_mA=round(-v["i(vdd)"] * 1000, 4), vout=round(v["v(out)"], 4),
                               min_margin_mV=min(marg.values()), min_dev=min(marg, key=marg.get),
                               nodes={k: round(val, 4) for k, val in v.items() if k.startswith("v(")})
        # AC metrics from ac deck raw (follower)
        dd = R.parse_raw(d / "raw" / f"ac_{var}_ss105.raw"); f = dd["frequency"].real
        H = dd["v(out)"] / dd["v(inp)"]; A = H / (1 - H)
        gain = 20 * math.log10(abs(A[0])); ugb = pm = None
        for i in range(len(f) - 1):
            if abs(A[i]) >= 1 >= abs(A[i + 1]):
                lf = math.log10(f[i]) + (math.log10(f[i + 1]) - math.log10(f[i])) * \
                     math.log10(abs(A[i])) / (math.log10(abs(A[i])) - math.log10(abs(A[i + 1])))
                ugb = 10 ** lf
                ph = [np.angle(A[j], deg=True) for j in (i, i + 1)]
                ph = [x - 360 if x > 0 else x for x in ph]
                frac = (lf - math.log10(f[i])) / (math.log10(f[i + 1]) - math.log10(f[i]))
                pm = 180 + ph[0] + frac * (ph[1] - ph[0]); break
        row["ac_ss105"] = dict(gain_dB=round(gain, 2), ugb_MHz=round(ugb / 1e6, 3),
                               pm_deg=round(pm, 1))
        out["variants"][var] = row
        print("PSRR", var, row["ss105"], row["ac_ss105"], "idd", row["op_ss105"]["idd_mA"], flush=True)
    save("results_psrr.json", out)
    return out

def phase_psrr_check():
    """D-nominal + slew for best variant (allRC_trim) vs base, ss105.
    D deck via R.d_deck with bias_and_trim monkeypatched to variant."""
    orig_bias = R.bias_and_trim
    results = {}
    for var in ("base", "allRC_trim"):
        sub = M44 / f"psrrcheck_{var}"
        for s in ("decks", "logs", "raw"):
            (sub / s).mkdir(parents=True, exist_ok=True)
        R.M = sub
        R.bias_and_trim = lambda corner, code, vdd_src=None, dis_src=None, bias_ramp=False, var=var: \
            bias_variant(corner, code, var, vdd_src=vdd_src)
        # OP for gen_ic
        names = [R.op_deck("ss105")]
        bad = R.run_all(names, f"psrrcheck {var} op")
        names = [R.d_deck(f"d_nom_code0_ss105_{var}", "ss105", 0, gen_ic=R.gen_ic("ss105"))]
        bad += R.run_all(names, f"psrrcheck {var} D")
        results[var] = dict(bad=bad, D=R.D_of(names[0]))
        print("PSRRCHECK", var, results[var], flush=True)
    R.bias_and_trim = orig_bias
    save("results_psrr_check.json", results)
    return results


def phase_psrr_diag():
    """Path isolation ss105 follower PSRR@fchop + candidate fixes."""
    corner="ss105"; lib,reslib,temp,vdd=CORN[corner]
    def hdrx(name):
        return (f"{name}\n.include {PDK}/design.ngspice\n.lib {PDK}/sm141064.ngspice {lib}\n"
                f".lib {PDK}/sm141064.ngspice {reslib}\n.options temp={temp}\n")
    decks={}
    # A integrated, trim/gen/ref removed
    bias=bias_variant(corner,0,"base",vdd_src=f"Vdd vdd 0 DC {vdd} AC 1")
    lines=[l for l in bias.splitlines() if not any(k in l for k in
           ("Xgen","Xtrimref","Xtrim ","Vref_bg","Vclamp","Vsel","Vdis"))]
    # Xtrim line continuation lines start with +
    lines=[l for l in lines if not l.startswith("+")]
    decks["psrrdiag_notrim_ss105"]=(hdrx("psrrdiag_notrim_ss105")+R.ota_sub()+"\n" +
        "\n".join(lines)+"\nVin inp 0 DC 1.65 AC 0\n"+chop_src(vdd)+
        "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop\n"
        f"Cl out 0 3p\n.ac dec 50 10 500meg\n.control\nop\nprint i(vdd) v(out)\nrun\nset filetype=ascii\n"
        f"write {M44}/psrr/raw/psrrdiag_notrim_ss105.raw v(out) v(vdd)\n.endc\n.end\n")
    # B core-only (no chop switches/clamps/trim), I sizes, bulk=vss
    sub,_=M43.core_sub(dict(tail_m=24,in_m=8,fold_m=8,ncasc_m=6,pmir_m=6,pcas_m=8))
    decks["psrrdiag_coreonly_ss105"]=(hdrx("psrrdiag_coreonly_ss105")+sub+
        f"Vdd vdd 0 DC {vdd} AC 1\n"+bias_base(3,9.0,11.5,2)+
        "Vin inp 0 DC 1.65 AC 0\nXota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_core\nCl out 0 3p\n"
        ".ac dec 50 10 500meg\n.control\nop\nprint i(vdd) v(out)\nrun\nset filetype=ascii\n"
        f"write {M44}/psrr/raw/psrrdiag_coreonly_ss105.raw v(out) v(vdd) v(pb_tail) v(nb_cascn)\n.endc\n.end\n")
    # C core-only, longer cascodes pcas16/L4 ncasc12/L6 pmir12 (area cost labelled)
    sub2,_=M43.core_sub(dict(tail_m=24,in_m=8,fold_m=8,ncasc_m=12,ncasc_l=6.0,pmir_m=12,pcas_m=16,pcas_l=4.0))
    decks["psrrdiag_core_longcasc_ss105"]=decks["psrrdiag_coreonly_ss105"]\
        .replace("psrrdiag_coreonly_ss105","psrrdiag_core_longcasc_ss105").replace(sub,sub2)
    # D integrated, output shunt cap 20p / 47p (in addition to Cl3p)
    for c in (20,47):
        n=f"psrrdiag_cl{c}p_ss105"
        decks[n]=psrr_deck(n,corner,"base","psrr").replace("Cl out 0 3p",f"Cl out 0 {3+c}p")
    # E integrated, local supply RC: R100 in vdd feed to OTA+bias? OTA only via vdd_ota
    t=psrr_deck("psrrdiag_suprc_ss105",corner,"base","psrr")
    t=t.replace("Xota inp out out vdd 0","Xota inp out out vdd_ota 0")
    t=t.replace("Cl out 0 3p","Cl out 0 3p\nRsup vdd vdd_ota 100\nCsup vdd_ota 0 1n")
    decks["psrrdiag_suprc_ss105"]=t
    # F integrated, chop gates AC-coupled to vdd (real driver supply) vs ideal gnd
    t=psrr_deck("psrrdiag_chopvdd_ss105",corner,"base","psrr")
    t=t.replace(f"Vchop chop 0 {vdd}",f"Vchop chop vdd {vdd}").replace("Vchopb chop_b 0 0","Vchopb chop_b vdd 0")
    decks["psrrdiag_chopvdd_ss105"]=t
    d,bad=run_decks("psrr",decks)
    out=dict(bad=bad,cases={})
    for n in decks:
        dd=R.parse_raw(d/"raw"/f"{n}.raw"); f=dd["frequency"].real
        y=-20*np.log10(np.abs(dd["v(out)"]/dd["v(vdd)"]))
        v=logv(d,n)
        out["cases"][n]=dict(psrr_dB={f"{fq:g}Hz":round(R.at_freq(f,y,fq),1) for fq in (500,10000,100000,409600,1e6)},
                             idd_mA=round(-v["i(vdd)"]*1000,4),vout=round(v["v(out)"],4))
        print("PSRRDIAG",n,out["cases"][n],flush=True)
    save("results_psrr_diag.json",out)
    return out

# ---------------- Hot-cal trim MC ----------------
def mc_family(tag, cal_corner, lsb, target, eval_corners):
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

def phase_hotcal():
    sub = M44 / "hotcal"
    for s in ("decks", "logs", "raw"):
        (sub / s).mkdir(parents=True, exist_ok=True)
    R.M = sub
    names = [R.op_deck(c) for c in ("ff105", "ffm40", "ss105", "ssm40")]
    bad = R.run_all(names, "hotcal op")
    out = dict(bad=bad, cal_source="043 bulk_vss nominal: lsb_ff105=75.64 span_ff=170.8 "
                                   "target_ff=-85.4; lsb_ss105=85.10 span_ss=82.7 target_ss=-41.3")
    out["ff_hotcal"] = mc_family("ff_hotcal", "ff105", 75.64, -85.4, ["ff105", "ffm40"])
    out["ss_hotcal"] = mc_family("ss_hotcal", "ss105", 85.10, -41.3, ["ss105", "ssm40"])
    save("results_hotcal.json", out)
    return out

# ---------------- Corner completion (added audit pass) ----------------
def _cmid(deck):
    assert "Cl out 0 3p" in deck
    return deck.replace("Cl out 0 3p", "Cmid mid 0 10p\nCl out 0 3p", 1)

def _buffol(name, corner):
    h, vdd = hdr(name, corner, fnoicor=True)
    return (h + pga_sub("buf_core", 24, 8, 8, 6, 6, 8) + f"Vdd vdd 0 {vdd}\n" +
        BUF_BIAS() + chop_src(vdd) +
        "Vin inp 0 DC 1.45 AC 1\nXbuf inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c buf_core\nCl out 0 3p\n"
        ".noise v(out) Vin dec 20 10 100meg\n.control\nop\nprint i(vdd) v(out)\nrun\nset filetype=ascii\n"
        f"setplot noise1\nwrite {M44}/pga/raw/{name}.raw onoise_spectrum inoise_spectrum\n.endc\n.end\n")

def phase_corners():
    """PGA resbuf+Cmid10 all tt/ss/ff -40/+105 (+tt27 ref): AC gain, noise
    folding ESTIMATE budget/corner, chopped tran at ssm40/ffm40.
    PSRR in10 vs base AC/PSRR at remaining corners."""
    corners = ("ss105","ssm40","ff105","ffm40","tt105","ttm40","tt27")
    decks = {}
    for c in corners:
        decks[f"pgafol_{c}_ac"] = pga_deck(f"pgafol_{c}_ac", c, "ac", "follower")
        decks[f"pgafol_{c}_noise"] = pga_deck(f"pgafol_{c}_noise", c, "noise", "follower")
        decks[f"pgafol_cl13_{c}_ac"] = pga_deck(f"pgafol_cl13_{c}_ac", c, "ac", "follower").replace("Cl out 0 3p","Cl out 0 13p")
        decks[f"pgaresbuf_cmid10_{c}_ac"] = _cmid(pga_deck(f"pgaresbuf_cmid10_{c}_ac", c, "ac", "resbuf"))
        decks[f"buffol_{c}_noise"] = _buffol(f"buffol_{c}_noise", c)
    for c in ("ssm40","ffm40"):
        for lab, vin in (("dc0","1.45"),("dcp20","1.47"),("dcm20","1.43")):
            n=f"pgaresbuf_cmid10_{c}_tran_{lab}"
            decks[n]=_cmid(pga_deck(n,c,"tran","resbuf",tran_vin=vin))
    d,bad = run_decks("pga", decks)
    def beta_res(f, R1=2000.0, Rf=16000.0, Cfb=47e-12):
        Zf=Rf/(1+1j*2*math.pi*f*Rf*Cfb); return R1/(R1+Zf)
    out=dict(bad=bad, note="noise = folding ESTIMATE fnoicor=1 PSD+A(f) Cl13 proxy for Cmid10 comp, LPF sampled alias; NOT tran-noise; referral PGA input, 20mVpk sine",
             pga={}, tran={})
    for c in corners:
        T=CORN[c][2]+273.15
        fold=fold_general(d/"raw"/f"pgafol_{c}_noise.raw", d/"raw"/f"pgafol_cl13_{c}_ac.raw", beta_res)
        f=np.unique(np.concatenate([np.linspace(1,1000,2000),np.logspace(3,7.7,20000)]))
        Hnorm2=1.0/(1.0+(f/(1/(2*math.pi*16000*47e-12)))**2)
        res_psd=(4*kB*T*2000+4*kB*T*16000/64)*Hnorm2
        dn=R.parse_raw(d/"raw"/f"buffol_{c}_noise.raw"); fx=dn["frequency"].real
        psd_b=np.abs(dn["onoise_spectrum"])**2; Sch=np.zeros_like(f)
        for nn in range(1,40,2):
            w=4/(math.pi**2*nn*nn)
            Sch+=w*ill(fx,psd_b,np.abs(f-nn*FCHOP))+w*ill(fx,psd_b,f+nn*FCHOP)
        budget={}
        for fc in (None,100e3,50e3,20e3):
            lab="none" if fc is None else f"{fc/1e3:g}kHz"
            ota=fold["lpf"][lab]["sampled_instant_uV"]
            res=alias_integral(res_psd,f,fc)*1e6
            buf=alias_integral(Sch,f,fc)/8*1e6
            tot=math.sqrt(ota**2+res**2+buf**2)
            budget[lab]=dict(ota_uV=round(ota,4),resistor_uV=round(res,4),buffer_uV=round(buf,4),
                total_uV=round(tot,4),SNDR20_dB=round(20*math.log10(0.020/math.sqrt(2)/(tot*1e-6)),2))
        v=logv(d,f"pgaresbuf_cmid10_{c}_ac"); vf=logv(d,f"pgafol_{c}_ac")
        marg,gm,ids=margins_from(vf,DEV_CORE,prefix="m.xpga.")
        out["pga"][c]=dict(temp_C=CORN[c][2],vdd=CORN[c][3],
            idd_mA=round(-v["i(vdd)"]*1000,4),power_mW=round(-v["i(vdd)"]*CORN[c][3]*1000,4),
            vout=round(v["v(out)"],4),gain=gain_at(d,f"pgaresbuf_cmid10_{c}_ac"),
            follower_ac=M43.ac_from_raw(d/"raw"/f"pgafol_{c}_ac.raw"),
            follower_cl13_ac=M43.ac_from_raw(d/"raw"/f"pgafol_cl13_{c}_ac.raw"),
            min_margin_mV=min(marg.values()),min_dev=min(marg,key=marg.get),
            fold=fold,budget_estimate=budget)
        print("CORNER",c,out["pga"][c]["gain"]["gain_500Hz"],out["pga"][c]["gain"]["bw_3dB_Hz"],
              budget["50kHz"],budget["none"],flush=True)
    for c in ("ssm40","ffm40"):
        for lab in ("dc0","dcp20","dcm20"):
            n=f"pgaresbuf_cmid10_{c}_tran_{lab}"
            st=tran_stats(d,n)
            dd=R.parse_raw(d/"raw"/f"{n}.raw"); t,vv=dd["time"],dd["v(mid)"]
            m=t>=48.82812e-6; st["mid_pp_mV"]=round(float(np.max(vv[m])-np.min(vv[m]))*1000,3)
            out["tran"][n]=st; print("TRAN",n,st,flush=True)
    # PSRR in10 vs base, remaining corners
    pdecks={}
    for c in ("ssm40","ff105","ffm40","tt105","ttm40","tt27"):
        for var,inm in (("base",8),("in10",10)):
            for kind in ("psrr","ac"):
                n=f"{kind}diag_{var}_{c}" if var=="in10" else f"{kind}_{var}_{c}"
                t=psrr_deck(n,c,"base",kind)
                if inm!=8:
                    for dname in ("Xmp1 nd1a g1","Xmp2 nd2a g2"):
                        old=[l for l in t.splitlines() if l.startswith(dname)][0]
                        t=t.replace(old,old.replace("m=8 par=8","m=10 par=10"))
                pdecks[n]=t
    pd,pbad=run_decks("psrr",pdecks)
    out["psrr_bad"]=pbad; out["psrr_in10_vs_base"]={}
    for c in ("ssm40","ff105","ffm40","tt105","ttm40","tt27"):
        row={}
        for var in ("base","in10"):
            pn=f"psrrdiag_{var}_{c}" if var=="in10" else f"psrr_{var}_{c}"
            an=f"acdiag_{var}_{c}" if var=="in10" else f"ac_{var}_{c}"
            dd=R.parse_raw(pd/"raw"/f"{pn}.raw"); f=dd["frequency"].real
            y=-20*np.log10(np.abs(dd["v(out)"]/dd["v(vdd)"]))
            v=logv(pd,pn); marg,gm,ids=margins_from(v,R.DEVICES,prefix="m.xota.")
            row[var]=dict(psrr_dB={f"{fq:g}Hz":round(R.at_freq(f,y,fq),1) for fq in (500,10000,100000,409600,1e6)},
                idd_mA=round(-v["i(vdd)"]*1000,4),min_margin_mV=min(marg.values()),
                min_dev=min(marg,key=marg.get),ac=M43.ac_from_raw(pd/"raw"/f"{an}.raw"))
        out["psrr_in10_vs_base"][c]=row
        print("PSRRCORNER",c,{k:(v["psrr_dB"]["409600Hz"],v["ac"]) for k,v in row.items()},flush=True)
    save("results_corners.json",out)
    return out


if __name__ == "__main__":
    which = sys.argv[1:] or ["pga", "psrr", "psrr_check", "hotcal"]
    for w in which:
        print("===", w, flush=True)
        globals()["phase_" + w]()
    comb = {}
    for fn, key in (("results_pga.json", "pga"), ("results_psrr.json", "psrr"),
                    ("results_psrr_check.json", "psrr_check"),
                    ("results_psrr_diag.json", "psrr_diag"), ("results_hotcal.json", "hotcal"),
                    ("results_pga_cmid10.json", "pga_cmid10"),
                    ("results_pga_ripple_diag.json", "pga_ripple_diag"),
                    ("results_pga_cap_cl13.json", "pga_cap_cl13"),
                    ("results_corners.json", "corners")):
        if (M44 / fn).exists():
            comb[key] = json.loads((M44 / fn).read_text())
    if comb:
        save("results.json", comb)
    print("DONE", which)
