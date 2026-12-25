#!/usr/bin/env python3
"""Mission066 slice A: CGA per-channel gain + CMS+PQ + dummy switches + class-AB PQ buffer.

GF180 ngspice transistor decks, ota_I/bias049 from blocks060.spice.
Mux slot 407 ns, sequence V(+100mV,gain1)/I(+10mV,gain8)/N(+1mV,gain8) repeating.
12 warmup slots = 4 full V/I/N cycles (periodic steady state; delta vs mission065
which warmed up at vin=0), then 6 measured slots = 2 cycles, err at slot+395ns.

Per-channel gain: Cin1 2p cinL-inn always + Cin2 14p cinL-cinBr; gain8 switch
cinBr-inn (I/N) vs dump switch cinBr-vcm (V). Cf 2p. Gain clocks change at
slot+10ns, inside AZ (inn/cinL held at vcm), so gain-switch injection is absorbed
by AZ/CMS low impedance. AZ 0-100, amp 100-400, PQ 0-290, sample 300-400 (065 timing).
CMS: inn-vcm during AZ. PQ: adc cap precharged from drive node during AZ+amp.

Dummy switches: half-size dummy TG, both terminals shorted to the sensitive node,
gates opposite phase to main TG (main W16/32 -> dummy Wn8/Wp16, L0.5).
Dummies at: cinL (az_in, amp_in), inn (az_unity, cms, gain8), cinBr (dump),
adc (pq, smp).

Class-AB buffer (attempt): PMOS/NMOS source-follower pair, diode level-shift
string (dn m8 / dp m8, L0.5) between gn/gp with inp at string midpoint,
bias src PMOS mirror m7 from pb_tail, sink NMOS mirror m4/L6 from pb_fold,
output SF mn m32 / mp m32 L0.5 (W320u each), PMOS bulks to own source
(own nwell), NMOS bulks to substrate. Two placements:
 bufout = buffer outside loop (Cf/AZ from ota out, PQ/sample from bufout)
 bufin  = buffer inside loop  (Cf/AZ unity from bufout, PQ/sample from bufout)
vs nobuf (PQ/sample/Cf from ota out). Cadc 2p and 20p, corners tt27/ss105/ff-40.
Control: nodummy_nobuf_cadc2. Failures preserved as-run; no deck tuning after matrix.
"""
import subprocess, json, os
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission066_cga")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BLOCKS = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission060_pga_vcm/blocks060.spice")
os.makedirs(f"{BASE}/decks", exist_ok=True); os.makedirs(f"{BASE}/results", exist_ok=True)
CM = 1.65; SLOT = 407
CH = [("V", 0.100, 1), ("I", 0.010, 8), ("N", 0.001, 8)]  # name, vin, gain
SLOTS = CH * 6          # 12 warmup + 6 measured
MEAS0 = 12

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

def pwl(points):
    return "PWL(" + " ".join(f"{t}n {v}" for t, v in points) + ")"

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
    # g8 value for slot s takes effect at s*SLOT+10 (inside AZ); before t=10
    # assume previous channel in cycle (N, gain8) for periodic state.
    vals = [1 if g == 8 else 0 for _, _, g in SLOTS]
    pts = [(0, 3.3 if vals[-1] else 0)]
    for s, v in enumerate(vals):
        t = s * SLOT + 10
        pts += [(t, 3.3 if vals[s - 1] else 0), (t + 2, 3.3 if v else 0)]
    pts.append((len(SLOTS) * SLOT, 3.3 if vals[-1] else 0))
    ptsb = [(t, 0 if v else 3.3) for t, v in pts]
    return pwl(pts), pwl(ptsb)

BUF = """.subckt classab_buf inp bufout vdd pb_tail pb_fold
Xsrc gn pb_tail vdd vdd pfet_03v3 w=10u l=1u m=7 par=7
Xdn gn gn inp 0 nfet_03v3 w=10u l=0.5u m=8 par=8
Xdp gp gp inp inp pfet_03v3 w=10u l=0.5u m=8 par=8
Xsink gp pb_fold 0 0 nfet_03v3 w=10u l=6u m=4 par=4
Xoutn vdd gn bufout 0 nfet_03v3 w=10u l=0.5u m=32 par=32
Xoutp 0 gp bufout bufout pfet_03v3 w=10u l=0.5u m=32 par=32
.ends classab_buf
"""

def cga_deck(corner, temp, dummy, bufmode, cadc):
    """bufmode: 'nobuf' | 'bufout' | 'bufin'"""
    slots = len(SLOTS)
    vin_pts = [(0, CM + SLOTS[0][1])]
    for s, (_, v, _) in enumerate(SLOTS):
        vin_pts += [(s * SLOT, CM + v), (s * SLOT + SLOT - 2, CM + v)]
    g8, g8b = g8_pwls()
    fb = "bufout" if bufmode == "bufin" else "out"     # Cf / AZ-unity node
    drv = "out" if bufmode == "nobuf" else "bufout"    # PQ / sample drive node
    deck = f"""m066 cga {corner}{temp} dummy={dummy} buf={bufmode} cadc={cadc}p
{head(corner, temp)}
Vcm vcm 0 {CM}
Vin vin 0 {pwl(vin_pts)}
Vaz az 0 {clock_pwl(slots, (0, 100))}
Vazb azb 0 {clockb_pwl(slots, (0, 100))}
Vamp amp 0 {clock_pwl(slots, (100, 400))}
Vampb ampb 0 {clockb_pwl(slots, (100, 400))}
Vsmp smp 0 {clock_pwl(slots, (300, 400))}
Vsmpb smpb 0 {clockb_pwl(slots, (300, 400))}
Vpq pq 0 {clock_pwl(slots, (0, 290))}
Vpqb pqb 0 {clockb_pwl(slots, (0, 290))}
Vg8 g8 0 {g8}
Vg8b g8b 0 {g8b}
Xota vcm inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
.subckt tg_big a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=16u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=32u l=0.5u m=1 par=1
.ends tg_big
{BUF if bufmode != 'nobuf' else ''}
{'Xbuf out bufout vdd pb_tail pb_fold classab_buf' if bufmode != 'nobuf' else ''}
Cin1 cinL inn 2p
Cin2 cinL cinBr 14p
Cf {fb} inn 2p
Cl out 0 1p
Cadc adc vcm {cadc}p
Xsw_az_in vcm cinL az azb vdd 0 tg_big
Xsw_amp_in vin cinL amp ampb vdd 0 tg_big
Xsw_az_unity {fb} inn az azb vdd 0 tg_big
Xsw_cms inn vcm az azb vdd 0 tg_big
Xsw_gain8 cinBr inn g8 g8b vdd 0 tg_big
Xsw_dump cinBr vcm g8b g8 vdd 0 tg_big
Xsw_pq {drv} adc pq pqb vdd 0 tg_big
Xsw_smp {drv} adc smp smpb vdd 0 tg_big
"""
    if dummy:
        # half-size dummy TG shorted to sensitive node, opposite-phase gates
        for nm, node, phi, phib in [
                ("az_in", "cinL", "az", "azb"), ("amp_in", "cinL", "amp", "ampb"),
                ("az_unity", "inn", "az", "azb"), ("cms", "inn", "az", "azb"),
                ("gain8", "inn", "g8", "g8b"), ("dump", "cinBr", "g8b", "g8"),
                ("pq", "adc", "pq", "pqb"), ("smp", "adc", "smp", "smpb")]:
            deck += (f"Xd_{nm}n {node} {phib} {node} 0 nfet_03v3 w=8u l=0.5u m=1 par=1\n"
                     f"Xd_{nm}p {node} {phi} {node} vdd pfet_03v3 w=16u l=0.5u m=1 par=1\n")
    deck += f".ic v(adc)={CM} v(out)={CM} v(inn)={CM} v(cinL)={CM} v(cinBr)={CM}"
    if bufmode != "nobuf":
        deck += f" v(bufout)={CM} v(Xbuf.gn)=2.73 v(Xbuf.gp)=0.82"
    deck += f"\n.tran 1n {slots * SLOT}n uic\n.control\nrun\n"
    for s in range(MEAS0, slots):
        k = s - MEAS0; t = s * SLOT + 395; t2 = s * SLOT + 295
        deck += (f"meas tran out{k} find v(out) at={t}n\n"
                 f"meas tran adc{k} find v(adc) at={t}n\n"
                 f"meas tran inn{k} find v(inn) at={t}n\n"
                 f"meas tran adc295_{k} find v(adc) at={t2}n\n")
        if bufmode != "nobuf":
            deck += f"meas tran buf{k} find v(bufout) at={t}n\n"
    deck += (f"meas tran iavg avg i(Vdd) from={MEAS0 * SLOT}n to={slots * SLOT}n\n"
             ".endc\n.end\n")
    return deck

def parse_meas(log):
    vals = {}
    for line in log.splitlines():
        if "=" in line:
            k, rest = line.split("=", 1)
            k = k.strip()
            try: vals[k] = float(rest.split()[0])
            except Exception: pass
    return vals

results = {}
variants = [(0, "nobuf", 2, "nodummy_nobuf_cadc2"),
            (1, "nobuf", 2, "dummy_nobuf_cadc2"),
            (1, "nobuf", 20, "dummy_nobuf_cadc20"),
            (1, "bufout", 2, "dummy_bufout_cadc2"),
            (1, "bufout", 20, "dummy_bufout_cadc20"),
            (1, "bufin", 2, "dummy_bufin_cadc2"),
            (1, "bufin", 20, "dummy_bufin_cadc20")]
for corner, temp in [("tt", 27), ("ss", 105), ("ff", -40)]:
    for dummy, bufmode, cadc, label in variants:
        name = f"cga_{corner}{temp}_{label}"
        vals = parse_meas(run_deck(name, cga_deck(corner, temp, dummy, bufmode, cadc)))
        rows = []
        for k in range(6):
            ch, vin, gain = SLOTS[MEAS0 + k]
            ideal = CM - gain * vin
            row = dict(slot=k, ch=ch, vin=vin, gain=gain, ideal=ideal,
                       out=vals.get(f"out{k}"), adc=vals.get(f"adc{k}"),
                       inn=vals.get(f"inn{k}"), buf=vals.get(f"buf{k}"),
                       adc295=vals.get(f"adc295_{k}"))
            for key in ("out", "adc", "buf", "adc295"):
                row[f"err_{key}_uV"] = None if row[key] is None else (row[key] - ideal) * 1e6
            row["err_adc_pct_swing"] = None if row["err_adc_uV"] is None else \
                abs(row["err_adc_uV"]) / (gain * vin * 1e6) * 100
            # gate: V <0.1% of 100mV swing =100uV; I/N small-ch <500uV
            gate = 100.0 if ch == "V" else 500.0
            row["gate_uV"] = gate
            row["pass"] = row["err_adc_uV"] is not None and abs(row["err_adc_uV"]) < gate
            rows.append(row)
        iavg = vals.get("iavg")
        results[name] = dict(corner=corner, temp=temp, dummy=dummy, buf=bufmode,
                             cadc_pF=cadc, iavg_uA=None if iavg is None else -iavg * 1e6,
                             power_mW=None if iavg is None else -iavg * 3.3 * 1e3,
                             rows=rows)
        print(name, "err_adc_uV[V I N V I N]=",
              [None if r["err_adc_uV"] is None else round(r["err_adc_uV"]) for r in rows],
              "pass=", [r["pass"] for r in rows],
              f"idd={results[name]['iavg_uA']:.0f}uA" if iavg else "idd=?")

# ---- standalone buffer DC offset + step settling (chosen sizing evidence) ----
for corner, temp in [("tt", 27), ("ss", 105), ("ff", -40)]:
    name = f"buf_dc_{corner}{temp}"
    deck = f"""m066 classab_buf dc {corner}{temp}
{head(corner, temp)}
Vin inp 0 1.65
{BUF}Xbuf inp bufout vdd pb_tail pb_fold classab_buf
Cl bufout 0 20p
.dc Vin 1.45 1.75 0.05
.control
set width=1000
run
print v(inp) v(bufout) v(Xbuf.gn) v(Xbuf.gp) i(Vdd) i(Vin)
.endc
.end
"""
    log = run_deck(name, deck); rows = []
    for line in log.splitlines():
        f = line.split()
        if len(f) >= 8:
            try:
                v = [float(x) for x in f[2:8]]
                rows.append(dict(vin=v[0], bufout=v[1], offset_uV=(v[1] - v[0]) * 1e6,
                                 gn=v[2], gp=v[3], idd_uA=-v[4] * 1e6, iin_uA=v[5] * 1e6))
            except Exception: pass
    results[name] = rows
    print(name, [(round(r["vin"], 2), round(r["offset_uV"])) for r in rows])

for corner, temp in [("tt", 27), ("ss", 105)]:
    for cadc in (2, 20):
        name = f"buf_step_{corner}{temp}_cadc{cadc}"
        deck = f"""m066 classab_buf step {corner}{temp} cadc{cadc}
{head(corner, temp)}
Vin inp 0 PWL(0 1.65 100n 1.65 102n 1.55 600n 1.55 602n 1.642 1100n 1.642)
{BUF}Xbuf inp bufout vdd pb_tail pb_fold classab_buf
Cl bufout 0 {cadc}p
.ic v(bufout)=1.65 v(Xbuf.gn)=2.73 v(Xbuf.gp)=0.82
.tran 0.5n 1100n uic
.control
run
meas tran b1a find v(bufout) at=200n
meas tran b1 find v(bufout) at=500n
meas tran b2a find v(bufout) at=700n
meas tran b2 find v(bufout) at=1000n
meas tran iavg avg i(Vdd) from=0 to=1100n
.endc
.end
"""
        vals = parse_meas(run_deck(name, deck))
        results[name] = dict(
            err_step_down_100ns_uV=(vals["b1a"] - 1.55) * 1e6,
            err_step_down_400ns_uV=(vals["b1"] - 1.55) * 1e6,
            err_step_up_100ns_uV=(vals["b2a"] - 1.642) * 1e6,
            err_step_up_400ns_uV=(vals["b2"] - 1.642) * 1e6,
            iavg_uA=-vals["iavg"] * 1e6)
        print(name, {k: round(v) for k, v in results[name].items()})

json.dump(results, open(f"{BASE}/results/results066.json", "w"), indent=1)
print("done", len(results), "decks")
