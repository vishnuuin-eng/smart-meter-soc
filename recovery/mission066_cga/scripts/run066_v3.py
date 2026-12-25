#!/usr/bin/env python3
"""Mission066 v3 ablation after v1 FAIL (see CGA_066_REPORT.md).
Hypotheses: (1) PQ during AZ + CMS short inn-vcm while AZ-unity on lets Cadc/buffer
load current drop across TG Ron and corrupt stored AZ charge -> sequence PQ 100-290
(amp only), CMS 0-80 early-off (AZ unity 0-100 re-settles inn).
(2) Half-size dummy over-injects at inn (main charge exits low-Z side) -> nodummy
and small dummy Wn2/Wp4 (1/8 main) ablations. (3) Small AZ/CMS/unity TG W4/8.
Same channels/gains/caps/buffer as v1. tt27/ss105; ff-40 only for v2e/v2b.
"""
import subprocess, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission066_cga")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BLOCKS = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission060_pga_vcm/blocks060.spice")
CM = 1.65; SLOT = 407
CH = [("V", 0.100, 1), ("I", 0.010, 8), ("N", 0.001, 8)]
SLOTS = CH * 6; MEAS0 = 12

def run_deck(name, deck):
    p = f"{BASE}/decks/{name}.spice"; open(p, "w").write(deck)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True, timeout=600)
    open(f"{BASE}/results/{name}.log", "w").write(r.stdout + r.stderr)
    return r.stdout + r.stderr

def head(corner, temp):
    c = {"tt": "typical"}.get(corner, corner)
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {c}
.lib {PDK}/sm141064.ngspice bjt_{c}
.lib {PDK}/sm141064.ngspice res_{c}
.lib {PDK}/sm141064.ngspice mimcap_{c}
.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {BLOCKS}
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
"""
def pwl(points): return "PWL(" + " ".join(f"{t}n {v}" for t, v in points) + ")"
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
def g8_pwls():
    vals = [1 if g == 8 else 0 for _, _, g in SLOTS]
    pts = [(0, 3.3 if vals[-1] else 0)]
    for s, v in enumerate(vals):
        t = s * SLOT + 10
        pts += [(t, 3.3 if vals[s - 1] else 0), (t + 2, 3.3 if v else 0)]
    pts.append((len(SLOTS) * SLOT, 3.3 if vals[-1] else 0))
    return pwl(pts), pwl([(t, 0 if v else 3.3) for t, v in pts])

BUF = """.subckt classab_buf inp bufout vdd pb_tail pb_fold
Xsrc gn pb_tail vdd vdd pfet_03v3 w=10u l=1u m=7 par=7
Xdn gn gn inp 0 nfet_03v3 w=10u l=0.5u m=8 par=8
Xdp gp gp inp inp pfet_03v3 w=10u l=0.5u m=8 par=8
Xsink gp pb_fold 0 0 nfet_03v3 w=10u l=6u m=4 par=4
Xoutn vdd gn bufout 0 nfet_03v3 w=10u l=0.5u m=32 par=32
Xoutp 0 gp bufout bufout pfet_03v3 w=10u l=0.5u m=32 par=32
.ends classab_buf
"""

def deck(corner, temp, dummy_wn, bufmode, cadc, small_az=False, kscale=1):
    """dummy_wn: 0=none, 8=half-size (Wp=2*wn), 2=small. Sequenced CMS/PQ."""
    slots = len(SLOTS)
    vin_pts = [(0, CM + SLOTS[0][1])]
    for s, (_, v, _) in enumerate(SLOTS):
        vin_pts += [(s * SLOT, CM + v), (s * SLOT + SLOT - 2, CM + v)]
    g8, g8b = g8_pwls()
    fb = "bufout" if bufmode == "bufin" else "out"
    drv = "out" if bufmode == "nobuf" else "bufout"
    aztg = "tg_small" if small_az else "tg_big"
    d = f"""m066v3 noCMS resized-switches kscale={kscale} cga {corner}{temp} dummyWn={dummy_wn} buf={bufmode} cadc={cadc}p small_az={small_az} seqPQ100-290 CMS0-80
{head(corner,temp).replace('bias049','bias049 params: kscale='+str(kscale))}
Vcm vcm 0 {CM}
Vin vin 0 {pwl(vin_pts)}
Vaz az 0 {clock_pwl(slots, (0, 100))}
Vazb azb 0 {clockb_pwl(slots, (0, 100))}
Vcms cms 0 {clock_pwl(slots, (0, 80))}
Vcmsb cmsb 0 {clockb_pwl(slots, (0, 80))}
Vamp amp 0 {clock_pwl(slots, (100, 400))}
Vampb ampb 0 {clockb_pwl(slots, (100, 400))}
Vsmp smp 0 {clock_pwl(slots, (300, 400))}
Vsmpb smpb 0 {clockb_pwl(slots, (300, 400))}
Vpq pq 0 {clock_pwl(slots, (100, 290))}
Vpqb pqb 0 {clockb_pwl(slots, (100, 290))}
Vg8 g8 0 {g8}
Vg8b g8b 0 {g8b}
Xota vcm inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
.subckt tg_big a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=16u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=32u l=0.5u m=1 par=1
.ends tg_big
.subckt tg_small a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=4u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=8u l=0.5u m=1 par=1
.ends tg_small
.subckt tg_mid a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=8u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=16u l=0.5u m=1 par=1
.ends tg_mid
.subckt tg_tiny a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=2u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=4u l=0.5u m=1 par=1
.ends tg_tiny
{BUF if bufmode != 'nobuf' else ''}
{'Xbuf out bufout vdd pb_tail pb_fold classab_buf' if bufmode != 'nobuf' else ''}
Cin1 cinL inn 2p
Cin2 cinL cinBr 14p
Cf {fb} inn 2p
Cl out 0 1p
Cadc adc vcm {cadc}p
Xsw_az_in vcm cinL az azb vdd 0 tg_mid
Xsw_amp_in vin cinL amp ampb vdd 0 tg_mid
Xsw_az_unity {fb} inn az azb vdd 0 tg_tiny
Xsw_gain8 cinBr inn g8 g8b vdd 0 tg_big
Xsw_dump cinBr vcm g8b g8 vdd 0 tg_big
Xsw_pq {drv} adc pq pqb vdd 0 tg_mid
Xsw_smp {drv} adc smp smpb vdd 0 tg_mid
"""
    if dummy_wn:
        # half-size dummy of each resized main: mid Wn8->dummy4, tiny Wn2->dummy1
        for nm, node, phi, phib, dwn in [
                ("az_in", "cinL", "az", "azb", dummy_wn), ("amp_in", "cinL", "amp", "ampb", dummy_wn),
                ("az_unity", "inn", "az", "azb", dummy_wn/4),
                ("pq", "adc", "pq", "pqb", dummy_wn), ("smp", "adc", "smp", "smpb", dummy_wn)]:
            d += (f"Xd_{nm}n {node} {phib} {node} 0 nfet_03v3 w={dwn}u l=0.5u m=1 par=1\n"
                  f"Xd_{nm}p {node} {phi} {node} vdd pfet_03v3 w={2*dwn}u l=0.5u m=1 par=1\n")
    d += f".ic v(adc)={CM} v(out)={CM} v(inn)={CM} v(cinL)={CM} v(cinBr)={CM}"
    if bufmode != "nobuf":
        d += f" v(bufout)={CM} v(Xbuf.gn)=2.73 v(Xbuf.gp)=0.82"
    d += f"\n.tran 1n {slots * SLOT}n uic\n.control\nrun\n"
    for s in range(MEAS0, slots):
        k = s - MEAS0; t = s * SLOT + 395; t2 = s * SLOT + 295
        d += (f"meas tran out{k} find v(out) at={t}n\nmeas tran adc{k} find v(adc) at={t}n\n"
              f"meas tran inn{k} find v(inn) at={t}n\nmeas tran adc295_{k} find v(adc) at={t2}n\n")
        if bufmode != "nobuf":
            d += f"meas tran buf{k} find v(bufout) at={t}n\n"
    d += f"meas tran iavg avg i(Vdd) from={MEAS0*SLOT}n to={slots*SLOT}n\n.endc\n.end\n"
    return d

def parse(log):
    vals = {}
    for line in log.splitlines():
        if "=" in line:
            k, rest = line.split("=", 1)
            try: vals[k.strip()] = float(rest.split()[0])
            except Exception: pass
    return vals

variants = [
    ("v3a_nobuf_cadc2", 0, "nobuf", 2, False, 1, [("tt", 27), ("ss", 105), ("ff", -40)]),
    ("v3b_bufin_cadc2", 0, "bufin", 2, False, 1, [("tt", 27), ("ss", 105), ("ff", -40)]),
    ("v3c_bufin_cadc20", 0, "bufin", 20, False, 1, [("tt", 27), ("ss", 105)]),
    ("v3d_nobuf_cadc20", 0, "nobuf", 20, False, 1, [("tt", 27), ("ss", 105)]),
    ("v3e_bufin_cadc2_halfdummy", 4, "bufin", 2, False, 1, [("tt", 27), ("ss", 105)]),
    ("v3f_bufin_cadc2_kscale3", 0, "bufin", 2, False, 3, [("tt", 27), ("ss", 105)]),
]
results = {}
for label, dwn, bufmode, cadc, saz, kscale, corners in variants:
    for corner, temp in corners:
        name = f"cga_{corner}{temp}_{label}"
        vals = parse(run_deck(name, deck(corner, temp, dwn, bufmode, cadc, saz, kscale)))
        rows = []
        for k in range(6):
            ch, vin, gain = SLOTS[MEAS0 + k]; ideal = CM - gain * vin
            row = dict(slot=k, ch=ch, vin=vin, gain=gain, ideal=ideal,
                       out=vals.get(f"out{k}"), adc=vals.get(f"adc{k}"),
                       inn=vals.get(f"inn{k}"), buf=vals.get(f"buf{k}"),
                       adc295=vals.get(f"adc295_{k}"))
            for key in ("out", "adc", "buf", "adc295"):
                row[f"err_{key}_uV"] = None if row[key] is None else (row[key] - ideal) * 1e6
            row["err_adc_pct_swing"] = abs(row["err_adc_uV"]) / (gain * vin * 1e6) * 100
            row["gate_uV"] = 100.0 if ch == "V" else 500.0
            row["pass"] = abs(row["err_adc_uV"]) < row["gate_uV"]
            rows.append(row)
        results[name] = dict(corner=corner, temp=temp, dummy_wn=dwn, buf=bufmode,
                             cadc_pF=cadc, small_az=saz, seq="PQ100-290,noCMS,resizedSW", kscale=kscale,
                             iavg_uA=-vals["iavg"] * 1e6, power_mW=-vals["iavg"] * 3.3e3,
                             rows=rows)
        print(name, [round(r["err_adc_uV"]) for r in rows], [r["pass"] for r in rows],
              f"idd={results[name]['iavg_uA']:.0f}uA inn={[round(r['inn'],4) for r in rows[:3]]}")
json.dump(results, open(f"{BASE}/results/results066_v3.json", "w"), indent=1)
print("done v3", len(results))
