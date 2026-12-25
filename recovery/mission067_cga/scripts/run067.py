#!/usr/bin/env python3
"""Mission067 slice A: differential CGA redesign + crosstalk alpha proof.

GF180 ngspice-42, bias049 from blocks060.spice (mission060), ota_I device
sizes as Gm1 starting point. Mux slot 407 ns, CM 1.65 V, channels
V(+100 mV diff, gain1)/I(+10 mV, gain8)/N(+1 mV, gain8) as 065/066
(now differential: vinp/vinn = CM +/- vin/2, ideal out diff = -gain*vin).
Gates (066): V |err|<100 uV, I/N |err|<500 uV at slot+395 ns on ADC caps.
Alpha gate (064/066 decision): alpha = delta_err_small / prev_out_step
< 2.2e-6, measured with prev = +/-100 mV (V, gain1) then N(+1 mV, gain8):
alpha = (errN(prev+) - errN(prev-)) / 200 mV. Also prev I +/-10 mV gain8
(step 160 mV) and prev 0 reference. 065 single-ended alpha was 0.0027.

Redesign vs 066 single-ended (FAIL 0/126, injection mV, CMS short fights AZ):
- Fully differential folded-cascode Gm1 (PMOS in m8/L2, tail m24, NMOS fold
  m8/L6 on pb_fold, NMOS cascode m6/L3 nb_cascn, PMOS cascode load m6/m8/L2)
  + CMFB: resistive sense (100k/side) -> PMOS-pair error amp actuating the
  PMOS load bias pb_cmfb; cascode bias from diode stack tracking pb_cmfb
  with ideal 10u*s sink (bias-gen simplification, flagged). No mirror load.
- Split-cap CMS: Cf = 2x(2Cf) series per side, midpoint switched to vcm
  during AZ only (common-mode sampled on both halves, inn never shorted
  to vcm -> no CMS/AZ fight). Midpoint switch injection is common-mode.
- Bottom-plate sequencing: AZ-early (inn unity + CMS mid) 0-88 ns opens
  first; AZ (cinL=vcm, cinBr=vcm discharge, both sides) 0-100 ns;
  gain8 connect cinBr-inn only at amp start (102 ns) for I/N, dump
  cinBr-vcm held through amp for V. Amp input 102-400, PQ 102-290,
  sample 300-400 (066 v2 sequencing). No dummy switches (differential
  cancellation instead of 066 half-dummy which over-injected).
- Class-AB Gm2: 066 source-follower pair per side (out m16, diode string
  m4, src m4/sink m2) INSIDE loop (Cf/AZ/PQ/sample from bufout).
  Variant v1 omits Gm2 (Gm1 drives Cf/Cadc directly) as control.
- Cap scaling variant: Cf 2p/Cin16p (066 caps) vs Cf 0.5p/Cin4p
  (beta=1/9 same, load ~4x smaller -> UGB up; injection/Cf worse but
  differential; kT/C noise up, flagged not measured here).
- Mismatch variant: p-side Cin x1.01, Cf x0.99, TG Wn x1.05 (deterministic
  1% cap mismatch probe; nominal matched alpha alone would be optimistic).
- Bias scale variant s=2: Gm1 m x2 (gm x2 at same Vov), CMFB/stack x2.

Sequences: VIN = 12 warmup + 6 measured V/I/N slots. XTALK decks repeat
[prev, N] x6, measure last two N slots (periodic). ZERO deck repeats
[Z gain8, Z gain1] -> injection/offset floor at zero input.
Tolerances tightened vs 066 (reltol 3e-5, vntol 1e-8, abstol 1e-13,
max step 0.5 ns) because alpha gate is sub-uV; a tol/step sensitivity
deck pair checks the numerical floor.
"""
import subprocess, json, os, csv, sys
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission067_cga")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BLOCKS = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission060_pga_vcm/blocks060.spice")
os.makedirs(f"{BASE}/decks", exist_ok=True); os.makedirs(f"{BASE}/results", exist_ok=True)
CM = 1.65; SLOT = 407

def run_deck(name, deck):
    p = f"{BASE}/decks/{name}.spice"; open(p, "w").write(deck)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True, timeout=900)
    open(f"{BASE}/results/{name}.log", "w").write(r.stdout + r.stderr)
    return r.stdout + r.stderr

def head(corner, temp, tight=True, ks=1):
    c = {"tt": "typical"}.get(corner, corner)
    tol = "reltol=3e-5 abstol=1e-13 vntol=1e-8 gmin=1e-13" if tight else \
          "reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12"
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {c}
.lib {PDK}/sm141064.ngspice bjt_{c}
.lib {PDK}/sm141064.ngspice res_{c}
.lib {PDK}/sm141064.ngspice mimcap_{c}
.options temp={temp} {tol}
.include {BLOCKS}
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 params: kscale={ks}
Vcm vcm 0 {CM}
"""

def gm1(s=1, in_m=8, in_l=2.0, ks=1):
    """Differential folded-cascode Gm1 + CMFB. s = m scale (int)."""
    return f""".subckt gm1diff inp inn outp outn vdd vss pb_tail pb_fold nb_cascn vcm sensep sensen
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m={24*s} par={24*s}
Xmp1 nd1a inp nt nt pfet_03v3 w=10u l={in_l}u m={in_m*s} par={in_m*s}
Xmp2 nd2a inn nt nt pfet_03v3 w=10u l={in_l}u m={in_m*s} par={in_m*s}
Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=6.0u m={8*s} par={8*s}
Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=6.0u m={8*s} par={8*s}
Xmnc1 outp nb_cascn nd1a nd1a nfet_03v3 w=10u l=3.0u m={6*s} par={6*s}
Xmnc2 outn nb_cascn nd2a nd2a nfet_03v3 w=10u l=3.0u m={6*s} par={6*s}
Rnf1 nd1a nd1b 0.01
Rnf2 nd2a nd2b 0.01
* PMOS cascode load, bias pb_cmfb from CMFB, cascode bias diode stack
* pload split: fixed m5 on pb_loadf + CMFB aux m1 (weak CMFB by design:
* full-gain CMFB loop oscillates, AZ unity reset sets CM each slot)
Xmpl1 no1 pb_loadf vdd vdd pfet_03v3 w=10u l=2.0u m={5*s} par={5*s}
Xmpl1a no1 pb_cmfb vdd vdd pfet_03v3 w=10u l=2.0u m={1*s} par={1*s}
Xmpl2 no2 pb_loadf vdd vdd pfet_03v3 w=10u l=2.0u m={5*s} par={5*s}
Xmpl2a no2 pb_cmfb vdd vdd pfet_03v3 w=10u l=2.0u m={1*s} par={1*s}
Xmpc1 outp pb_casc no1 no1 pfet_03v3 w=10u l=2.0u m={8*s} par={8*s}
Xmpc2 outn pb_casc no2 no2 pfet_03v3 w=10u l=2.0u m={8*s} par={8*s}
* fixed cascode-bias stack (top gate NOT pb_cmfb: CMFB voltage would
* starve the stack and cap branch current at the stack sink value)
Xmpd pb_loadf pb_loadf vdd vdd pfet_03v3 w=10u l=2.0u m={6*s} par={6*s}
Iloadf pb_loadf vss {10*s*ks}u
Xmpa na1 pb_loadf vdd vdd pfet_03v3 w=10u l=2.0u m={6*s} par={6*s}
Xmpb pb_casc pb_casc na1 na1 pfet_03v3 w=10u l=2.0u m={8*s} par={8*s}
Istack pb_casc vss {10*s*ks}u
* CMFB weak: sense attenuation ~1/10 (Rsv), NMOS pair + diode PMOS loads
* (gain ~0.5), aux pload m1/6. Full-gain mirror CMFB oscillated rail-rail.
* sense from low-Z buffer outputs (resistors on Gm1 out kill Aol:
* 100k -> Aol 27, 5Meg -> 1336, both measured)
Rs1 sensep sense 100k
Rs2 sensen sense 100k
Csense sense vss 0.2p
Rsv sense vcm 5.5k
Xctail ntc pb_fold vss vss nfet_03v3 w=10u l=6.0u m={4*s} par={4*s}
Xcmn1 ncd1 sense ntc vss nfet_03v3 w=10u l=2.0u m={8*s} par={8*s}
Xcmn2 pb_cmfb vcm ntc vss nfet_03v3 w=10u l=2.0u m={8*s} par={8*s}
Xcmp1 ncd1 ncd1 vdd vdd pfet_03v3 w=10u l=0.5u m={2*s} par={2*s}
Xcmp2 pb_cmfb pb_cmfb vdd vdd pfet_03v3 w=10u l=0.5u m={2*s} par={2*s}
Ccmfb pb_cmfb vss 5p
.ends gm1diff
"""

def buf_subckt(bm=16, bb=1):
    return f""".subckt classab_buf inp bufout vdd pb_tail pb_fold
Xsrc gn pb_tail vdd vdd pfet_03v3 w=10u l=1u m={4*bb} par={4*bb}
Xdn gn gn inp 0 nfet_03v3 w=10u l=0.5u m=4 par=4
Xdp gp gp inp inp pfet_03v3 w=10u l=0.5u m=4 par=4
Xsink gp pb_fold 0 0 nfet_03v3 w=10u l=6u m={2*bb} par={2*bb}
Xoutn vdd gn bufout 0 nfet_03v3 w=10u l=0.5u m={bm} par={bm}
Xoutp 0 gp bufout bufout pfet_03v3 w=10u l=0.5u m={bm} par={bm}
.ends classab_buf
"""

def pwl(points):
    out = []
    for t, v in points:
        if out and out[-1][0] == t and out[-1][1] == v: continue
        if out and t < out[-1][0]: t = out[-1][0]
        out.append((t, v))
    return "PWL(" + " ".join(f"{t}n {v}" for t, v in out) + ")"

def clock_pwl(slots, phase):
    pts = [(0, 0)]
    for s in range(slots):
        a = s * SLOT + phase[0]; b = s * SLOT + phase[1]
        pts += [(a, 0), (a + 2, 3.3), (b, 3.3), (b + 2, 0)]
    pts.append((slots * SLOT, 0)); return pwl(pts)

def clockb_pwl(slots, phase):
    pts = [(0, 3.3)]
    for s in range(slots):
        a = s * SLOT + phase[0]; b = s * SLOT + phase[1]
        pts += [(a, 3.3), (a + 2, 0), (b, 0), (b + 2, 3.3)]
    pts.append((slots * SLOT, 3.3)); return pwl(pts)

def per_slot_clock(seq, on_fn):
    """on_fn(slot_dict)->list of (start,end) on-intervals within slot."""
    pts = [(0, 0)]
    for s, ch in enumerate(seq):
        for a, b in on_fn(ch):
            pts += [(s*SLOT+a, 0), (s*SLOT+a+2, 3.3), (s*SLOT+b, 3.3), (s*SLOT+b+2, 0)]
    pts.append((len(seq)*SLOT, 0))
    # merge: sort, drop duplicate-time conflicts keeping max voltage step order
    return pwl(pts)

def invert_pwl_str(s):
    toks = s[4:-1].split()
    out = []
    for i in range(0, len(toks), 2):
        out += [toks[i], "0" if float(toks[i+1]) > 1 else "3.3"]
    return "PWL(" + " ".join(out) + ")"

# channel dict: name, vin(diff), gain
V = dict(name="V", vin=0.100, gain=1); Vm = dict(name="Vm", vin=-0.100, gain=1)
I = dict(name="I", vin=0.010, gain=8); Im = dict(name="Im", vin=-0.010, gain=8)
N = dict(name="N", vin=0.001, gain=8)
Z8 = dict(name="Z8", vin=0.0, gain=8); Z1 = dict(name="Z1", vin=0.0, gain=1)

def cga_deck(corner, temp, seq, meas_slots, cf=0.5, buf=True, s=1, cadc=2,
             mismatch=False, tight=True, tmax=0.5, bm=16, cl=0.2, in_m=8, in_l=2.0,
             tg_wn=4.0, aze_end=88, az_end=100, amp_start=102, rcf=0, caz=0, raz=0,
             ks=1, bb=1):
    slots = len(seq)
    vinp, vinn = [(0, CM + seq[0]["vin"]/2)], [(0, CM - seq[0]["vin"]/2)]
    for k, ch in enumerate(seq):
        vinp += [(k*SLOT, CM+ch["vin"]/2), (k*SLOT+SLOT-2, CM+ch["vin"]/2)]
        vinn += [(k*SLOT, CM-ch["vin"]/2), (k*SLOT+SLOT-2, CM-ch["vin"]/2)]
    # gain8 connect: amp only (102-400) when gain8; dump: AZ always + amp if gain1
    g8 = per_slot_clock(seq, lambda ch: [(amp_start, 400)] if ch["gain"] == 8 else [])
    dump = per_slot_clock(seq, lambda ch: [(0, az_end)] + ([(amp_start, 400)] if ch["gain"] == 1 else []))
    fb = {"p": "bufp" if buf else "outp", "n": "bufn" if buf else "outn"}
    fbp, fbn = fb["p"], fb["n"]
    d = f"""m067 diff cga {corner}{temp} cf={cf}p buf={buf} s={s} cadc={cadc}p mism={mismatch}
{head(corner, temp, tight, ks)}
VinP vinp 0 {pwl(vinp)}
VinN vinn 0 {pwl(vinn)}
Vaze aze 0 {clock_pwl(slots, (0, aze_end))}
Vazeb azeb 0 {clockb_pwl(slots, (0, aze_end))}
Vaz az 0 {clock_pwl(slots, (0, az_end))}
Vazb azb 0 {clockb_pwl(slots, (0, az_end))}
Vamp amp 0 {clock_pwl(slots, (amp_start, 400))}
Vampb ampb 0 {clockb_pwl(slots, (amp_start, 400))}
Vsmp smp 0 {clock_pwl(slots, (300, 400))}
Vsmpb smpb 0 {clockb_pwl(slots, (300, 400))}
Vpq pq 0 {clock_pwl(slots, (amp_start, 290))}
Vpqb pqb 0 {clockb_pwl(slots, (amp_start, 290))}
Vg8 g8 0 {g8}
Vg8b g8b 0 {invert_pwl_str(g8)}
Vdump dump 0 {dump}
Vdumpb dumpb 0 {invert_pwl_str(dump)}
{gm1(s, in_m, in_l, ks)}
Xgm1 innp innn outp outn vdd 0 pb_tail pb_fold nb_cascn vcm {fbp} {fbn} gm1diff
{buf_subckt(bm, bb) if buf else ''}
{'Xbufp outp bufp vdd pb_tail pb_fold classab_buf' if buf else ''}
{'Xbufn outn bufn vdd pb_tail pb_fold classab_buf' if buf else ''}
"""
    for side, vin, inn, out in [("p", "vinp", "innp", "outp"), ("n", "vinn", "innn", "outn")]:
        cin_f = 1.01 if (mismatch and side == "p") else 1.0
        cf_f = 0.99 if (mismatch and side == "p") else 1.0
        wn = tg_wn*1.05 if (mismatch and side == "p") else tg_wn
        d += f""".subckt tg_{side} a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w={wn}u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w={2*tg_wn}u l=0.5u m=1 par=1
.ends tg_{side}
Cin1{side} cinL{side} {inn} {cf*cin_f}p
Cin2{side} cinL{side} cinBr{side} {7*cf*cin_f}p
CfA{side} {inn} cfM{side} {2*cf*cf_f}p
CfB{side} cfM{side} cfR{side} {2*cf*cf_f}p
Rcf{side} cfR{side} {fb[side]} {rcf}
Cl{side} {out} 0 {cl}p
Cadc{side} adc{side} vcm {cadc}p
Xsw_az_in{side} vcm cinL{side} az azb vdd 0 tg_{side}
Xsw_amp_in{side} {vin} cinL{side} amp ampb vdd 0 tg_{side}
Xsw_az_unity{side} {fb[side]} azR{side} aze azeb vdd 0 tg_{side}
Raz{side} azR{side} {inn} {raz}
Caz{side} cazN{side} 0 {caz}p
Xsw_caz{side} {out} cazN{side} az azb vdd 0 tg_{side}
Xsw_cms{side} cfM{side} vcm aze azeb vdd 0 tg_{side}
Xsw_gain8{side} cinBr{side} {inn} g8 g8b vdd 0 tg_{side}
Xsw_dump{side} cinBr{side} vcm dump dumpb vdd 0 tg_{side}
Xsw_pq{side} {fb[side]} adc{side} pq pqb vdd 0 tg_{side}
Xsw_smp{side} {fb[side]} adc{side} smp smpb vdd 0 tg_{side}
"""
    ic = " ".join(f"v({n})={CM}" for n in
                  ["adcp","adcn","outp","outn","innp","innn","cinLp","cinLn",
                   "cinBrp","cinBrn","cfMp","cfMn"] + (["bufp","bufn"] if buf else []))
    ic += (" v(pb_tail)=2.406 v(pb_fold)=0.869 v(nb_cascn)=1.458"
           " v(Xbias.pb_bias)=2.5 v(Xbias.nxb)=0.8"
           f" v(Xgm1.pb_cmfb)=2.4 v(Xgm1.pb_casc)=1.52 v(Xgm1.pb_loadf)=2.4"
           f" v(Xgm1.na1)=2.4 v(Xgm1.no1)=2.4 v(Xgm1.no2)=2.4 v(Xgm1.sense)={CM}"
           f" v(Xgm1.nt)=2.66 v(Xgm1.nd1a)=0.76 v(Xgm1.nd2a)=0.76"
           f" v(Xgm1.nd1b)=0.76 v(Xgm1.nd2b)=0.76 v(Xgm1.ntc)=0.85 v(Xgm1.ncd1)=2.4")
    if buf:
        ic += " v(Xbufp.gn)=2.73 v(Xbufp.gp)=0.82 v(Xbufn.gn)=2.73 v(Xbufn.gp)=0.82"
    d += f".ic {ic}\n"
    d += f".tran {tmax}n {slots*SLOT}n 0 {tmax}n uic\n.control\nset numdgt=12\nrun\n"
    for k, sidx in enumerate(meas_slots):
        for dt, tag in [(150, "150"), (200, "200"), (295, "295"), (395, "395")]:
            t = sidx*SLOT + dt
            d += (f"meas tran adcp{k}_{tag} find v(adcp) at={t}n\n"
                  f"meas tran adcn{k}_{tag} find v(adcn) at={t}n\n"
                  f"meas tran outp{k}_{tag} find v(outp) at={t}n\n"
                  f"meas tran outn{k}_{tag} find v(outn) at={t}n\n")
        t = sidx*SLOT + 395
        d += (f"meas tran adccm{k} find v(adcp) at={t}n\n"
              f"meas tran adccmn{k} find v(adcn) at={t}n\n"
              f"meas tran inncm{k} find v(innp) at={t}n\n"
              f"meas tran inncmn{k} find v(innn) at={t}n\n"
              f"meas tran pbcmfb{k} find v(Xgm1.pb_cmfb) at={t}n\n")
    d += (f"meas tran iavg avg i(Vdd) from={meas_slots[0]*SLOT}n to={slots*SLOT}n\n"
          ".endc\n.end\n")
    return d

def parse_meas(log):
    vals = {}
    for line in log.splitlines():
        if "=" in line:
            k, rest = line.split("=", 1); k = k.strip()
            try: vals[k] = float(rest.split()[0])
            except Exception: pass
    return vals

def eval_seq(name, deck, seq, meas_slots):
    vals = parse_meas(run_deck(name, deck))
    rows = []
    for k, sidx in enumerate(meas_slots):
        ch = seq[sidx]; ideal = -ch["gain"]*ch["vin"]
        row = dict(slot=sidx, ch=ch["name"], vin=ch["vin"], gain=ch["gain"], ideal=ideal)
        for tag in ("150", "200", "295", "395"):
            for node, pp, nn in (("adcd","adcp","adcn"), ("outd","outp","outn")):
                vp, vn = vals.get(f"{pp}{k}_{tag}"), vals.get(f"{nn}{k}_{tag}")
                v = None if vp is None or vn is None else vp-vn
                row[f"err_{node}_{tag}_uV"] = None if v is None else (v-ideal)*1e6
        row["adc_cm_V"] = None if vals.get(f"adccm{k}") is None else \
            (vals[f"adccm{k}"]+vals[f"adccmn{k}"])/2
        row["inn_cm_V"] = None if vals.get(f"inncm{k}") is None else \
            (vals[f"inncm{k}"]+vals[f"inncmn{k}"])/2
        row["pb_cmfb_V"] = vals.get(f"pbcmfb{k}")
        gate = 100.0 if ch["name"] in ("V", "Vm") else 500.0
        row["gate_uV"] = gate
        e = row["err_adcd_395_uV"]
        row["pass"] = e is not None and abs(e) < gate
        rows.append(row)
    iavg = vals.get("iavg")
    return dict(rows=rows, iavg_uA=None if iavg is None else -iavg*1e6,
                power_mW=None if iavg is None else -iavg*3.3*1e3)

VARIANTS = [
    ("v1_nobuf_cf2_in8L2", dict(cf=2.0, buf=False)),
    ("v2_buf_cf05_in4L1_rcf1k", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000)),
    ("v3_buf_cf05_in4L1_rcf1k_mism", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000, mismatch=True)),
    ("v4_buf_cf05_in4L1_rcf1k_cadc20", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000, cadc=20)),
    ("v5_buf_cf05_in4L1_rcf1k_caz1", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000, caz=1.0)),
    ("v6_buf_cf05_in8L2", dict(cf=0.5, buf=True)),
]
CORNERS = [("tt", 27), ("ss", 105), ("ff", -40)]

def _job(args):
    name, deck, seq, meas, meta = args
    r = eval_seq(name, deck, seq, meas)
    r.update(meta)
    return name, r

def main():
    from multiprocessing import Pool
    only = sys.argv[1] if len(sys.argv) > 1 else None
    jobs = []
    seq_vin = [V, I, N]*6; meas_vin = list(range(12, 18))
    for corner, temp in CORNERS:
        for label, kw in VARIANTS:
            name = f"cga_{corner}{temp}_{label}"
            if only and only not in name: continue
            jobs.append((name, cga_deck(corner, temp, seq_vin, meas_vin, tight=False, tmax=1.0, **kw),
                         seq_vin, meas_vin, dict(corner=corner, temp=temp, variant=label, seq="VIN")))
    for corner, temp in CORNERS:
        for label, kw in [("v2_buf_cf05_in4L1_rcf1k", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000)),
                          ("v3_buf_cf05_in4L1_rcf1k_mism", dict(cf=0.5, buf=True, in_m=4, in_l=1.0, rcf=1000, mismatch=True))]:
            for prev_name, prev in [("Vp", V), ("Vm", Vm), ("Ip", I), ("Im", Im), ("Z1", Z1)]:
                seq = [prev, N]*4; meas = [5, 7]
                name = f"xt_{corner}{temp}_{label}_prev{prev_name}"
                if only and only not in name: continue
                jobs.append((name, cga_deck(corner, temp, seq, meas, **kw), seq, meas,
                             dict(corner=corner, temp=temp, variant=label, prev=prev_name)))
            seq = [Z8, Z1]*4; meas = [4, 5, 6, 7]
            name = f"zero_{corner}{temp}_{label}"
            if not only or only in name:
                jobs.append((name, cga_deck(corner, temp, seq, meas, **kw), seq, meas,
                             dict(corner=corner, temp=temp, variant=label, seq="ZERO")))
    if not only:
        for tag, kw2 in [("loose", dict(tight=False)), ("step1n", dict(tmax=1.0))]:
            for prev_name, prev in [("Vp", V), ("Vm", Vm)]:
                seq = [prev, N]*4; meas = [7]
                name = f"xt_tt27_v2_prev{prev_name}_{tag}"
                jobs.append((name, cga_deck("tt", 27, seq, meas, cf=0.5, buf=True,
                                            in_m=4, in_l=1.0, rcf=1000, **kw2), seq, meas,
                             dict(corner="tt", temp=27, variant="v2_numfloor_"+tag, prev=prev_name)))
    results = {}
    with Pool(3) as pool:
        for name, r in pool.imap_unordered(_job, jobs):
            results[name] = r
            print(name, [(x["ch"], None if x["err_adcd_395_uV"] is None else round(x["err_adcd_395_uV"],1))
                         for x in r["rows"]],
                  f"idd={r['iavg_uA']:.0f}uA" if r["iavg_uA"] else "idd=?", flush=True)
    xt = {}
    for name, r in results.items():
        if name.startswith("xt_") and "numfloor" not in r.get("variant",""):
            xt.setdefault((r["corner"], r["variant"]), {})[r["prev"]] = r["rows"][-1]["err_adcd_395_uV"]
    alpha = {}
    for (corner, label), d in sorted(xt.items()):
        if all(k in d for k in ("Vp","Vm","Ip","Im","Z1")):
            a = dict(errN_prevVp_uV=d["Vp"], errN_prevVm_uV=d["Vm"],
                     errN_prevIp_uV=d["Ip"], errN_prevIm_uV=d["Im"], errN_prevZ1_uV=d["Z1"],
                     alpha_V=(d["Vp"]-d["Vm"])*1e-6/0.200,
                     alpha_I=(d["Ip"]-d["Im"])*1e-6/0.160,
                     alpha_V_vs0=(d["Vp"]-d["Z1"])*1e-6/0.100, gate=2.2e-6)
            a["pass"] = abs(a["alpha_V"]) < 2.2e-6 and abs(a["alpha_I"]) < 2.2e-6
            alpha[f"{corner}_{label}"] = a
            print("ALPHA", corner, label, {k: (f"{v:.3e}" if isinstance(v,float) and abs(v)<0.01 else v) for k,v in a.items()}, flush=True)
    for tag in ("loose", "step1n"):
        e = {}
        for prev_name in ("Vp", "Vm"):
            r = results.get(f"xt_tt27_v2_prev{prev_name}_{tag}")
            if r: e[prev_name] = r["rows"][0]["err_adcd_395_uV"]
        if len(e) == 2:
            alpha[f"numfloor_{tag}"] = dict(errN_prevVp_uV=e["Vp"], errN_prevVm_uV=e["Vm"],
                                            alpha_V=(e["Vp"]-e["Vm"])*1e-6/0.2)
            print(f"NUMFLOOR {tag} errN Vp={e['Vp']:.3f} Vm={e['Vm']:.3f} "
                  f"alpha_V={(e['Vp']-e['Vm'])*1e-6/0.2:.3e}", flush=True)
    if not only:
        json.dump(dict(results=results, alpha=alpha),
                  open(f"{BASE}/results/results067.json", "w"), indent=1)
        with open(f"{BASE}/results/results067.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["deck","corner","temp","variant","seq_or_prev","ch","vin_V","gain",
                        "err_adc_150_uV","err_adc_200_uV","err_adc_295_uV","err_adc_395_uV",
                        "err_out_395_uV","adc_cm_V","gate_uV","pass","idd_uA"])
            for name, r in sorted(results.items()):
                for x in r["rows"]:
                    w.writerow([name, r.get("corner"), r.get("temp"), r.get("variant"),
                                r.get("seq") or r.get("prev"), x["ch"], x["vin"], x["gain"],
                                x["err_adcd_150_uV"], x["err_adcd_200_uV"], x["err_adcd_295_uV"],
                                x["err_adcd_395_uV"], x["err_outd_395_uV"], x["adc_cm_V"],
                                x["gate_uV"], x["pass"], r["iavg_uA"]])
        print("done", len(results), "decks")

if __name__ == "__main__":
    main()
