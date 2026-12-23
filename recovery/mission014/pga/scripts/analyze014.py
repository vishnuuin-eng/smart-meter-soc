#!/usr/bin/env python3
"""Aggregate MISSION014 (no sims): derived trim + flicker math, report.md."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
tran = {}
for b in ("tran1", "tran2"):
    for r in json.loads((HERE / f"results_{b}.json").read_text()):
        tran[r["name"]] = r
noise_new = {r["name"]: r for r in
             json.loads((HERE / "results_noise.json").read_text())}
ledger = json.loads((HERE / "ledger.json").read_text())

# Prior measured (not re-run): mission013 d1/b2, mission012 AC/noise.
TT_UNCOMP = dict(drift=523.68, mV_cyc=5.1141, ripple=5.155, power=0.4829)
TT_PKT = dict(resid=0.40, ripple=5.296, offset_mV=-2.55, power=0.4829)
FF125_DRIFT = 385.0  # mission012, approx (3.76 mV/cyc)
PRIOR_NOISE = [
 dict(corner="tt27", fnoicor=0, inoise={"10": 576.02, "50": 242.09,
      "500": 73.03, "102400": 16.08}, stat=2.5325, pga_nd=0.5268,
      total_nd=0.6653, sndr=86.55, enbw=469897, src="012"),
 dict(corner="tt27", fnoicor=1, inoise={"10": 1946.01, "50": 820.07,
      "500": 242.10, "102400": 21.79}, stat=8.5288, pga_nd=0.7139,
      total_nd=0.8214, sndr=84.72, enbw=469897, src="012"),
 dict(corner="ss125", fnoicor=0, inoise={"10": 681.61, "50": 285.86,
      "500": 86.27, "102400": 20.91}, stat=2.9885, pga_nd=0.6424,
      total_nd=0.7601, sndr=85.39, enbw=363402, src="012"),
]
PKT_KTC_UV = 0.140  # mission013 analytic packet kT/C nd est

# ---- packet robustness derived ----
rows = []
def add_row(corner, uncomp_drift, uncomp_mVcyc, resid, ripple_c, power):
    q_req = uncomp_mVcyc  # mV/cyc * Cf(1pF) = fC/cyc
    rows.append(dict(
        corner=corner, uncomp_drift_uV_us=uncomp_drift,
        uncomp_mV_per_cycle=uncomp_mVcyc,
        resid_fixed_tt_packet_uV_us=resid,
        packet_effect_uV_us=round(resid - uncomp_drift, 2),
        Q_required_fC=round(q_req, 3),
        Q_required_pct_of_tt=round(q_req / 5.115 * 100, 1),
        swing_required_mV_at_31fF=round(q_req / 31 * 1000, 1),
        ripple_comp_mVpp=ripple_c, power_mW=power,
        excursion_20ms_fixed_mV=round(resid * 20, 1)))
add_row("tt27", TT_UNCOMP["drift"], TT_UNCOMP["mV_cyc"], TT_PKT["resid"],
        TT_PKT["ripple"], TT_PKT["power"])
for corner, u, c in [("ss125", "p1_ss125_uncomp", "p2_ss125_pkt_tt"),
                     ("ffm40", "p3_ffm40_uncomp", "p4_ffm40_pkt_tt"),
                     ("ssm40", "p5_ssm40_uncomp", "p6_ssm40_pkt_tt")]:
    add_row(corner, tran[u]["drift_uV_per_us_cyc2end"],
            tran[u]["drift_mV_per_cycle"],
            tran[c]["drift_uV_per_us_cyc2end"],
            tran[c]["late_cycle_pp_mV"], tran[c]["power_mW"])
m20 = tran["p7_tt_pkt_m20pct"]["drift_uV_per_us_cyc2end"]
p20 = tran["p8_tt_pkt_p20pct"]["drift_uV_per_us_cyc2end"]
sens_per_pct = (m20 - p20) / 40.0          # uV/us per +1% packet (sign: resid falls)
sens_per_fC = sens_per_pct / (0.01 * 5.115)  # (uV/us)/fC
q_span = max(r["Q_required_fC"] for r in rows) - \
         min(r["Q_required_fC"] for r in rows)
trim = {}
for target in (5.0, 1.0, 0.5):
    step = 2 * target / sens_per_fC  # max quantisation resid = step/2*sens
    trim[str(target)] = dict(
        max_resid_uV_us=target, excursion_20ms_mV=target * 20,
        Q_step_max_fC=round(step, 4),
        swing_step_max_mV_at_31fF=round(step / 31 * 1000, 3),
        steps_over_measured_span=math.ceil(q_span / step),
        bits_over_measured_span=math.ceil(math.log2(q_span / step + 1)))

# ---- flicker derived ----
noise_rows = []
for r in PRIOR_NOISE:
    noise_rows.append(dict(corner=r["corner"], fnoicor=r["fnoicor"],
        src=r["src"], inoise_nV=r["inoise"], stationary_uV=r["stat"],
        pga_nd_uV=r["pga_nd"], total_nd_uV=r["total_nd"],
        sndr20_dB=r["sndr"], enbw_Hz=r["enbw"]))
for r in noise_new.values():
    noise_rows.append(dict(corner=r["corner"], fnoicor=r["fnoicor"],
        src="014", inoise_nV=r["inoise_nV_rtHz"],
        stationary_uV=r["stationary_inoise_uV_40_500Hz"],
        pga_nd_uV=r["pga_nd_est_uV"], total_nd_uV=r["total_nd_est_uV"],
        sndr20_dB=r["sndr20_est_dB"], enbw_Hz=r["gain_enbw_Hz"],
        gain50=r["gain"]["50"], bw_Hz=r["bw_3db_Hz"],
        power_mW=r["power_op_mW"]))
order = {"tt27": 0, "ss125": 1, "ssm40": 2, "ffm40": 3}
noise_rows.sort(key=lambda r: (order[r["corner"]], r["fnoicor"]))
for r in noise_rows:
    tot_pkt = math.hypot(r["total_nd_uV"], PKT_KTC_UV)
    r["total_nd_with_packet_ktc_uV"] = round(tot_pkt, 4)
    r["sndr20_with_packet_ktc_dB"] = round(
        20 * math.log10(20 / math.sqrt(2) * 1000 / tot_pkt), 2)
    r["verdict_est"] = ("PASS" if r["sndr20_dB"] >= 85 else "FAIL") + \
        f" SNDR85; pga_nd {'<=' if r['pga_nd_uV'] <= 0.684 else '>'}0.684max"
pairs = {}
for corner in ("tt27", "ss125", "ssm40"):
    f0 = next(r for r in noise_rows if r["corner"] == corner and r["fnoicor"] == 0)
    f1 = next(r for r in noise_rows if r["corner"] == corner and r["fnoicor"] == 1)
    exc = {}
    for fq in ("50", "500", "102400"):
        exc[fq] = round(math.sqrt(max(f1["inoise_nV"][fq]**2 -
                                      f0["inoise_nV"][fq]**2, 0)), 2)
    # effective PSD exponent alpha (S~f^-alpha) of excess, 50->500Hz
    alpha = 2 * math.log10(exc["50"] / exc["500"]) if exc["500"] > 0 else None
    pairs[corner] = dict(
        inoise102k_ratio_f1_f0=round(f1["inoise_nV"]["102400"] /
                                     f0["inoise_nV"]["102400"], 3),
        excess_nV_rtHz=exc, excess_alpha_50_500Hz=round(alpha, 3),
        pga_nd_f0=f0["pga_nd_uV"], pga_nd_f1=f1["pga_nd_uV"],
        sndr_f0=f0["sndr20_dB"], sndr_f1=f1["sndr20_dB"],
        sndr_delta_dB=round(f1["sndr20_dB"] - f0["sndr20_dB"], 2))
# required nd reduction for SNDR20>=85 incl ADC term (3.25/8) + packet kT/C
total_max = 20 / math.sqrt(2) * 1000 / 10**(85 / 20)
pga_max = math.sqrt(total_max**2 - (3.25 / 8)**2 - PKT_KTC_UV**2)
need = {}
for r in noise_rows:
    if r["fnoicor"] == 1:
        need[r["corner"]] = dict(
            pga_nd_uV=r["pga_nd_uV"], pga_nd_max_uV=round(pga_max, 3),
            voltage_reduction_pct=round(max(0.0, (1 - pga_max /
                                        r["pga_nd_uV"]) * 100), 1),
            inoise102k_target_nV=round(r["inoise_nV"]["102400"] *
                                       min(1.0, pga_max / r["pga_nd_uV"]), 2))

out = {
 "schema": "mission014/pga/1.0",
 "budget": {"cap_ngspice": 12, "spent": len(ledger),
            "basis": "fresh bounded cap, all invocations counted; "
                     "tt tran + tt/ss125 f0 noise reused from 013/012, not re-run"},
 "ledger": ledger,
 "tran": tran, "noise_new": noise_new,
 "packet_robustness": rows,
 "packet_sensitivity_tt": {
   "resid_m20pct_uV_us": m20, "resid_p20pct_uV_us": p20,
   "resid_interp_0pct_uV_us": round((m20 + p20) / 2, 2),
   "sensitivity_uV_us_per_pct_packet": round(sens_per_pct, 3),
   "sensitivity_uV_us_per_fC": round(sens_per_fC, 1),
   "Q_span_measured_fC": round(q_span, 3),
   "trim_resolution_table": trim,
   "ff125_prior_drift_uV_us": FF125_DRIFT},
 "flicker": {"rows": noise_rows, "pairs_f0_f1": pairs,
             "total_nd_max_for_85dB_uV": round(total_max, 4),
             "pga_nd_max_incl_adc_packet_uV": round(pga_max, 4),
             "reduction_needed_fnoicor1": need},
 "verdicts": {
   "packet_fixed_tt_trim": "FAIL across corners: resid -372 ss125, -72 ff-40, "
     "-653 ss-40 uV/us (overcompensation; ss-40 uncomp drift sign-flips -130)",
   "packet_trimmed": "PASS screen only if bipolar trim -1.27..+5.11fC "
     "(measured span 6.38fC) with resolution per table; MOS packet unmeasured",
   "flicker_fnoicor1": "FAIL est SNDR20 tt84.72/ss125 83.72/ss-40 84.66; "
     "ff-40 85.40 marginal PASS est (f0 not run). No spec relaxation.",
   "CHOPPED_NOISE_BLOCKED": True, "SNDR_NOT_QUALIFIED": True,
   "production_approved": False, "pushed": False}}
(HERE / "results.json").write_text(json.dumps(out, indent=1))

def trow(r):
    return (f"| {r['corner']} | {r['uncomp_drift_uV_us']:+.1f} | "
            f"{r['resid_fixed_tt_packet_uV_us']:+.1f} | "
            f"{r['packet_effect_uV_us']:+.1f} | {r['Q_required_fC']:+.2f} | "
            f"{r['Q_required_pct_of_tt']:+.0f}% | "
            f"{r['swing_required_mV_at_31fF']:+.0f} | "
            f"{r['excursion_20ms_fixed_mV']:+.0f} | {r['power_mW']:.3f} |")
def nrow(r):
    i = r["inoise_nV"]
    return (f"| {r['corner']} | {r['fnoicor']} | {i['50']:.0f} | "
            f"{i['500']:.0f} | {i['102400']:.2f} | {r['stationary_uV']:.2f} | "
            f"{r['pga_nd_uV']:.3f} | {r['total_nd_uV']:.3f} | "
            f"{r['sndr20_dB']:.2f} | {r['sndr20_with_packet_ktc_dB']:.2f} | "
            f"{r['src']} |")
rep = f"""# MISSION014 pga — packet-comp corner robustness + flicker fnoicor

**Verdicts: (1) Fixed tt packet trim FAILs across corners — residual
−372 µV/µs ss125, −72 ff−40, −653 ss−40; ss−40 uncompensated drift
sign-flips to −130 µV/µs, so trim must be BIPOLAR, measured span
−1.27…+5.11 fC/cycle. Packet transfer itself is corner-invariant
(−522…−524 µV/µs) and tt ±20% sensitivity is linear
({sens_per_pct:.2f} µV/µs per 1%). Trimmed packet remains PASS screen
only; MOS packet switches unmeasured. (2) fnoicor=1 flicker FAILs
SNDR20 estimate at tt 84.72 / ss125 83.72 / ss−40 84.66 dB
(ff−40 85.40 marginal PASS est., f0 not run). No spec relaxation.
CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained. ngspice
{len(ledger)}/12 counted. Production NOT approved, no push.**

Base: mission013 (tt drift +523.7 µV/µs, packet 5.115 fC resid
+0.40, servo/reset FAIL) + mission012 (gain 8.000, nd/SNDR method,
tt/ss125 fnoicor=0, tt fnoicor=1). Those decks reused, not re-run.
Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.
Corners (012 def.): tt typical/27 °C/3.3 V, ss125 ss/125/3.0,
ff−40 ff/−40/3.6, ss−40 ss/−40/3.0 — process/temp/supply confounded,
attribution to temperature alone is not supported except ss125 vs
ss−40 (same process/supply). Ideal chop/reset/packet switches;
Cs8p/Cf1p/Csv0.25p, vin=vcm, reset preset 0–2 µs, 60 µs tran.

## 1. Packet compensation robustness (8/12 sims)

Fixed packet = mission013 b2 verbatim: Ccomp 31 fF, vhi=vcm+165 mV,
Q=5.115 fC/cycle into n1. ±20% at tt via swing 132/198 mV [M].

| corner | uncomp drift µV/µs | resid fixed-tt-pkt | pkt effect | Q_req fC/cyc | % of tt | swing_req mV@31fF | 20 ms excursion fixed mV | power mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
""" + "\n".join(trow(r) for r in rows) + f"""
(20 ms excursion = linear extrapolation resid×20 ms; output would
rail long before at ss corners — magnitude shows fixed trim is
unusable, not a predicted waveform. tt row: mission013 d1/b2 reused [M]; ff125 prior drift ≈+385 µV/µs
[012] ⇒ Q_req ≈3.76 fC, inside span.)

Findings:

- **Drift is strongly corner-dependent and sign-flipping [M]:**
  +524 tt, +451 ff−40, +150 ss125, **−130 ss−40** µV/µs. A
  unipolar packet DAC cannot cover ss−40; required swing at 31 fF
  is −41…+165 mV about vcm (bipolar), span {q_span:.2f} fC.
  Per-device-only trim at room temp is insufficient in principle:
  ss process alone moves +150 (125 °C) to −130 (−40 °C), so
  temperature-tracking (sampled trim servo, 013 [P]) or temp-
  calibrated trim is mandatory, not optional.
- **Packet transfer is corner-invariant [M]:** fixed packet shifts
  drift by −522.3/−523.5/−523.4 µV/µs at ss125/ff−40/ss−40
  (tt −523.3 implied), i.e. charge delivery/settling of the ideal-
  switch packet does not degrade at corners; all corner failure
  is drift-source variation, not packet delivery. MOS-switch
  packet (charge injection, Ron, clock feedthrough) remains [U]
  and could break this invariance.
- **Sensitivity linear [M]:** tt −20% ⇒ resid +105.06, +20% ⇒
  −104.24 µV/µs; interpolated 0% resid +0.41 vs b2 measured
  +0.40 (closure check PASS). Sensitivity {sens_per_pct:.2f} µV/µs
  per 1% packet = {sens_per_fC:.0f} (µV/µs)/fC [E from M].
- **Trim resolution [E]:** quantisation residual ≤ target over
  measured span {q_span:.2f} fC (no MC/margin included — real DAC
  needs headroom beyond span, [U]):

| max resid µV/µs | 20 ms excursion mV | Q step ≤ fC | swing step ≤ mV@31fF | steps/span | bits |
|---:|---:|---:|---:|---:|---:|
""" + "\n".join(
    f"| {v['max_resid_uV_us']} | {v['excursion_20ms_mV']:.0f} | "
    f"{v['Q_step_max_fC']} | {v['swing_step_max_mV_at_31fF']} | "
    f"{v['steps_over_measured_span']} | {v['bits_over_measured_span']} |"
    for v in trim.values()) + f"""
  Excursion scales with trim-update interval (resid × T_update);
  a per-mains-cycle sampled servo at ≤1 µV/µs resid bounds
  excursion to ≤20 mV/cycle [E]. Ripple with packet 5.3–6.2 mVpp
  [M], power unchanged by packet (behavioral switches) 0.438–
  0.527 mW by corner [M]; packet drive power [U].
- Gate-node mean offset vs vcm [M]: tt +2.85, ff−40 +4.63,
  ss125 +1.14, ss−40 +0.76 mV — not monotonic in drift
  (ff−40 highest gate offset, drift < tt); mechanism attribution
  remains [U] as in 013.

## 2. Flicker: fnoicor 0 vs 1 (4/12 sims, stationary noise)

Method = mission012 verbatim [E]: static OTA (chop switches →
100 Ω), AC/noise deck, inoise = input-referred PSD;
chopped_est = inoise(102.4 kHz)·√500, alias_est =
inoise(102.4 kHz)·√(ENBW/819.2), pga_nd = hypot of both,
total_nd adds ADC term 3.25/8 µV, SNDR20 = 20 mVpk sine vs
total_nd. Criteria (012): SNDR20 ≥85 dB, pga_nd ≤0.684 µV max /
0.50 pref. Last SNDR column adds 013 packet kT/C nd 0.140 µV [E].

| corner | fnoicor | inoise@50 nV/√Hz | @500 | @102.4k | stationary 40–500 Hz µV | pga_nd µV | total_nd µV | SNDR20 dB | +pkt kT/C dB | src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
""" + "\n".join(nrow(r) for r in noise_rows) + """
Paired f0→f1 [E from M PSDs]: inoise@102.4k ×1.36 tt, ×1.29 ss125,
×1.47 ss−40; excess (√(f1²−f0²)) @102.4k ≈14.7/17.0/16.1 nV/√Hz
tt/ss125/ss−40 — flicker excess is still large AT the chop
frequency, which is exactly where the chopped estimate samples it;
excess PSD exponent α≈1.0–1.1 (50→500 Hz, S∝f^−α). SNDR20 delta
f0→f1: tt −1.83, ss125 −1.67, ss−40 −2.27 dB. Stationary
40–500 Hz inoise 7.6–10.0 µV under f1 shows why unchopped
operation is impossible; chopping is load-bearing, not optional.

Required reduction under fnoicor=1 [E]: total_nd ≤0.795 µV for
85 dB ⇒ pga_nd ≤0.669 µV incl. ADC+packet terms. ss125 pga_nd
0.827 needs −19% voltage (−35% PSD; inoise@102.4k 26.93→≤21.8
nV/√Hz); ss−40 0.720 needs −7%; tt 0.714 needs −6%; ff−40 0.642
already meets it (margin 4%, estimate only). Levers [P, not run]:
larger input pair (flicker ∝1/(WL), but Cg↑ worsens charge
pumping §1 — coupled tradeoff), higher bias/gm, higher fchop
(samples PSD higher up the 1/f slope; drift ∝fchop, packet rate
↑), foundry fnoicor validation (policy C, owner-gated).

**Method limits (explicit):** stationary small-signal PSD with
static switches ≠ cyclostationary chopped noise. The estimate
samples PSD only at fchop, assumes ideal demodulation, no
switch charge-injection/settling noise, no aliasing structure
beyond the ENBW term, no MOS chop switches (FAIL 012), and
fnoicor is a model-correlation flag whose foundry validity is
unconfirmed (f1 may over/under-state real flicker). Therefore
PASS rows are not qualification and FAIL rows are estimate-FAILs
under the f1 model assumption; CHOPPED_NOISE_BLOCKED and
SNDR_NOT_QUALIFIED retained, fnoicor=1 FAIL preserved, no spec
relaxation. Gain ≈7.996–8.000 @50 Hz, BW 252–399 kHz [M] in new
noise decks, consistent with 012.

## 3. Ledger / next

{ledger_str} — 8 tran + 4 noise, all rc=0. Decks/logs/scripts/
results in this directory; replay would exceed cap (ledger guard
refuses). Next bounded work [P]: (1) MOS-switch bipolar packet DAC
screen (injection/Ron vs 0.02 fC step budget); (2) sampled trim
servo loop with temp drift ss +150→−130 µV/µs as plant;
(3) flicker lever screen (input-pair WL / bias / fchop) jointly
with drift, since Cg couples both; (4) foundry fnoicor query
(owner-gated, not sent). Production not approved; FAILs preserved:
fixed-trim packet, fnoicor=1 SNDR (3/4 corners), continuous
servo/reset (013), MOS chop (012).
""".replace("{ledger_str}",
            f"{len(ledger)}/12 ngspice: " +
            ", ".join(e["name"] for e in ledger))
(HERE / "report.md").write_text(rep)
print(rep)
