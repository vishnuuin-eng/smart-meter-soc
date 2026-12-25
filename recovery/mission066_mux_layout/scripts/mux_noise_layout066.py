#!/usr/bin/env python3
"""Mission 066 slice C: mux noise budget + phase-comp error + crosstalk memory
+ power/area decision matrix + floorplan geometry packer (SVG, no fills).

Inputs are ONLY the Mission 064 topology analysis / CSV and Mission 065 papers
report numbers (read 2026-12-25). Everything derived here is arithmetic /
behavioral ESTIMATE. This is NOT transistor simulation, NOT GDS, NOT DRC/LVS.
Retained FAILs are not retired by this script: flicker fnoicor=1, 20 mV SNDR,
tran-noise, large-step slew, charge injection, POR42, sensor/referral freezes.

Outputs (../results/): mux066_results.json, noise_budget066.csv,
phase_comp066.csv, crosstalk066.csv, decision_matrix066.csv,
floorplan066.csv, floorplan066.svg, and ../SUMMARY_066_MUX_LAYOUT.md
"""
import csv, json, math, os
from math import pi, sqrt, log10, exp, tan, acos

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)

kB = 1.380649e-23
T_HOT = 273.15 + 105.0
FS_CH = 819.2e3            # per-channel sample rate (064/065)
FS_TOT = 3 * FS_CH         # 2.4576 MHz mux clock
SLOT = 1.0 / FS_TOT        # 406.9 ns
BW = 500.0                 # metrology band, brickwall assumption
OSR = FS_CH / (2 * BW)     # 819.2
VIN_PK = 20e-3
SNDR_DB = 85.0
KEEPOUT_W, KEEPOUT_H = 1650.0, 200.0
KEEPOUT = KEEPOUT_W * KEEPOUT_H   # 330,000 um2

R = {}

# ---------------------------------------------------------------- 1. noise
nd_budget = (VIN_PK / sqrt(2)) / 10 ** (SNDR_DB / 20)     # V rms
R["noise"] = {
    "nd_budget_uVrms": nd_budget * 1e6,
    "flat_density_budget_nV_rtHz": nd_budget / sqrt(BW) * 1e9,
    "osr": OSR, "slot_ns": SLOT * 1e9,
    "note": "brickwall 500 Hz; decimation ENBW >500 Hz would tighten density budget",
}

def ktc_uV(Cs_pF, diff=True, T=T_HOT):
    v = sqrt(kB * T / (Cs_pF * 1e-12)) / sqrt(OSR)
    return v * (sqrt(2) if diff else 1.0) * 1e6

R["noise"]["ktc_diff_uV"] = {f"Cs{cs}pF": ktc_uV(cs) for cs in (2, 8, 16, 32, 48, 64)}
R["noise"]["ktc_single_ended_uV"] = {f"Cs{cs}pF": ktc_uV(cs, diff=False) for cs in (16, 32)}

# OTA white noise, sampled/aliased. Model (ESTIMATE, assumption-labelled):
# cap-share/CGA gain G=Cs/Cf=8, beta=Cf/(Cs+Cf)=1/9, noise gain NG=1/beta=9,
# input-referred factor NG/G = 1.125. Closed-loop BW fcl = beta*UGB.
# Per-sample variance (en*NG/G)^2 * (pi/2)*fcl, averaged over OSR uncorrelated
# samples. Continuous-only comparison: en*sqrt(BW). Alias power factor =
# pi*fcl/FS_CH. UGB ss105 post-RC = 7.84 MHz (064 sec 4.3, Mission 062).
NG_OVER_G = 9.0 / 8.0
def ota_white_uV(en_nV, ugb_MHz):
    fcl = ugb_MHz * 1e6 / 9.0
    return en_nV * 1e-9 * NG_OVER_G * sqrt((pi / 2) * fcl / OSR) * 1e6, fcl

ota_rows = []
for ugb in (7.84, 15.0, 23.5):          # as-is ss105 / upsized x~2 / x3 clock-class
    for en in (5, 8, 10, 12, 19):       # 19 = Wang CGA total IRN density (065)
        v, fcl = ota_white_uV(en, ugb)
        cont = en * sqrt(BW) / 1000.0   # uV, continuous in-band only
        ota_rows.append(dict(ugb_MHz=ugb, fcl_MHz=fcl / 1e6, en_nV_rtHz=en,
                             ota_white_sampled_uV=round(v, 4),
                             ota_white_continuous_uV=round(cont, 4),
                             alias_power_factor=round(pi * fcl / FS_CH, 3)))
R["noise"]["ota_white_scenarios"] = ota_rows

# Flicker: en_f(f) = en_w*sqrt(fc/f). Unchopped in-band 0.1..500 Hz integral.
# Ideal chopping translates flicker to fchop; in-band residual approx flat PSD
# en_w^2*fc/fchop over BW (demod/alias of PSD near fchop). Real residual is
# set by ripple/injection/settling -- fnoicor=1 FAIL retained, tran-noise owed.
flick_rows = []
for en, fc in ((8, 1e3), (8, 1e4), (8, 1e5), (12, 1e4)):
    unch = en * 1e-9 * NG_OVER_G * sqrt(fc * math.log(BW / 0.1)) * 1e6
    row = dict(en_nV=en, fc_Hz=fc, unchopped_uV=round(unch, 4))
    for fchop in (102.4e3, 409.6e3, 819.2e3):
        row[f"ideal_chop_resid_{int(fchop/1e3)}k_uV"] = round(
            en * 1e-9 * NG_OVER_G * sqrt(fc / fchop * BW) * 1e6, 4)
    flick_rows.append(row)
R["noise"]["flicker_scenarios"] = flick_rows
R["noise"]["flicker_exposure_vs_pga_chain"] = (
    "cap-share/CGA refers OTA noise x1.125 to input; resistive PGAx8 chain "
    "refers integrator-OTA noise /8. Ratio 9x voltage (19.1 dB): chopping "
    "must supply this. fnoicor=1 retained FAIL (prior SNDR20 est 83.7-85.4 dB "
    "with PGA ahead, Mission 014 via MEMORY) is NOT retired by ideal-chop math.")

# Budget scenarios (RSS). Allocations labelled: quant/DAC/ref are placeholders.
def rss(*xs): return sqrt(sum(x * x for x in xs))
scen = []
for name, en, ugb, flick_resid, ripple, xtalk in [
        ("optimistic en5 UGB7.84M", 5, 7.84, 0.03, 0.05, 0.02),
        ("nominal en8 UGB7.84M", 8, 7.84, 0.10, 0.10, 0.05),
        ("nominal en8 upsized UGB15M", 8, 15.0, 0.10, 0.10, 0.05),
        ("en10 UGB7.84M", 10, 7.84, 0.10, 0.10, 0.05),
        ("en12 UGB7.84M", 12, 7.84, 0.10, 0.10, 0.05),
        ("Wang-density en19 UGB7.84M", 19, 7.84, 0.10, 0.10, 0.05),
        ("nominal en8 + flicker resid 0.30uV", 8, 7.84, 0.30, 0.10, 0.05)]:
    ktc = ktc_uV(32)
    ota, _ = ota_white_uV(en, ugb)
    quant, dacref = 0.08, 0.10
    tot = rss(ktc, ota, flick_resid, ripple, xtalk, quant, dacref)
    scen.append(dict(scenario=name, ktc_Cs32_uV=round(ktc, 4), ota_white_uV=round(ota, 4),
                     flicker_resid_uV=flick_resid, ripple_uV=ripple, crosstalk_uV=xtalk,
                     quant_alloc_uV=quant, dac_ref_alloc_uV=dacref,
                     total_uV=round(tot, 4), budget_uV=round(nd_budget * 1e6, 4),
                     margin_dB=round(20 * log10(nd_budget * 1e6 / tot), 2),
                     sndr20_dB=round(20 * log10((VIN_PK / sqrt(2)) / (tot * 1e-6)), 2),
                     verdict="PASS(est)" if tot <= nd_budget * 1e6 else "FAIL(est)"))
R["noise"]["budget_scenarios"] = scen
# en ceiling at UGB 7.84M given nominal other terms
others = rss(ktc_uV(32), 0.10, 0.10, 0.05, 0.08, 0.10)
ota_allow = sqrt(max((nd_budget * 1e6) ** 2 - others ** 2, 0))
# invert ota_white: v_uV = en * NG/G * sqrt(pi/2*fcl/OSR) * 1e-3 (en in nV)
fcl0 = 7.84e6 / 9
en_max = ota_allow / (NG_OVER_G * sqrt((pi / 2) * fcl0 / OSR) * 1e-3)
R["noise"]["en_ceiling"] = dict(others_rss_uV=round(others, 4),
                                ota_allowance_uV=round(ota_allow, 4),
                                en_max_nV_rtHz_at_UGB7p84M=round(en_max, 2),
                                residual_allowance_after_nominal_uV=round(
                                    sqrt(max((nd_budget*1e6)**2 - scen[1]["total_uV"]**2, 0)), 4))
R["noise"]["aliasing_notes"] = [
    "kT/C already includes wideband switch-noise folding (equilibrium); do not add Ron noise separately.",
    "OTA white noise aliasing: sampled PSD in-band = continuous x pi*fcl/Fs_ch (power); fcl=0.87 MHz => x3.34 power, x1.83 voltage before NG/G.",
    "Mux does not change per-channel Fs/OSR if total clock 2.4576 MHz is held; it raises required fcl (settling in 407 ns slot), which raises alias factor unless en falls via gm/power.",
    "Chop harmonics alias: flicker/white PSD near fchop and Fs_ch harmonics folds to baseband; ideal-chop residual above is a lower bound, ripple/injection dominate in practice (065).",
    "Anti-alias: SC input has no inherent AA (unlike CT); out-of-band sensor noise/interference near Fs_ch harmonics aliases into 500 Hz. AA cap/resistor at mux input not yet sized -- open item, area in mux+AA allowance only 2,433 um2 (derived remainder, see floorplan).",
]

# ---------------------------------------------------------------- 2. phase
def phase_err_pct(dt, f=50.0, pf=0.5):
    dphi = 2 * pi * f * dt
    if pf >= 1.0:
        return (math.cos(dphi) - 1) * 100
    phi = acos(pf)
    return (math.cos(phi + dphi) / math.cos(phi) - 1) * 100

phase_rows = []
for label, dt in (("V-I adjacent slot", SLOT), ("V-N two slots", 2 * SLOT),
                  ("full per-ch sample (064 ref)", 1 / FS_CH)):
    for f in (50, 150, 250, 500, 1000, 2000):
        phase_rows.append(dict(pair=label, dt_ns=round(dt * 1e9, 1), f_Hz=f,
                               skew_deg=round(360 * f * dt, 5),
                               skew_urad=round(2 * pi * f * dt * 1e6, 1)))
R["phase"] = {"skew_table": phase_rows,
              "uncompensated_power_err_pct": {
                  f"dt{int(dt*1e9)}ns_PF{pf}": round(phase_err_pct(dt, 50, pf), 5)
                  for dt in (SLOT, 2 * SLOT) for pf in (1.0, 0.5, 0.1, 0.05)},
              "harmonic_power_err": []}
# Harmonic power error: Ph fraction fh of fundamental, harmonic PF phih
for h in (3, 5, 7, 11, 21, 40):
    f = 50 * h
    for fh, pfh in ((0.01, 0.707), (0.05, 0.707), (0.05, 0.1)):
        # rel. to fundamental power: fh * (cos(phih+dphi)/cos(phih)-1)
        e = fh * phase_err_pct(SLOT, f, pfh)
        R["phase"]["harmonic_power_err"].append(
            dict(harmonic=h, f_Hz=f, dt_ns=round(SLOT*1e9,1), skew_deg=round(360*f*SLOT,4),
                 harm_power_frac=fh, harm_PF=pfh, err_pct_of_fundamental=round(e, 6)))

# Fractional-delay compensation: delay I channel by -1/3 sample (or V by +1/3)
# at Fs_ch. Lagrange FIR order N, evaluate H(e^jw) vs ideal e^{-jw*D}, D=1/3.
def lagrange_coeffs(N, D):
    # nodes 0..N, evaluate interpolation at x=D
    c = []
    for k in range(N + 1):
        num = den = 1.0
        for m in range(N + 1):
            if m != k:
                num *= (D - m); den *= (k - m)
        c.append(num / den)
    return c

comp_rows = []
for N in (1, 3, 5, 7):
    c = lagrange_coeffs(N, 1.0 / 3.0)
    for bits in (None, 16, 24):
        cc = c if bits is None else [round(x * 2**bits) / 2**bits for x in c]
        worst = {}
        for f in (45, 50, 65, 150, 250, 500, 1000, 2000):
            w = 2 * pi * f / FS_CH
            H = sum(cc[k] * complex(math.cos(-w * k), math.sin(-w * k)) for k in range(N + 1))
            ideal = complex(math.cos(-w / 3), math.sin(-w / 3))
            ratio = H / ideal
            worst[f] = (abs(ratio) - 1, math.atan2(ratio.imag, ratio.real))
        comp_rows.append(dict(order=N, coeff_bits=bits or "float",
                              coeffs=[round(x, 6) for x in cc],
                              mag_err_ppm={f: round(v[0]*1e6, 3) for f, v in worst.items()},
                              phase_resid_urad={f: round(v[1]*1e6, 3) for f, v in worst.items()},
                              equiv_resid_skew_ns_at_50Hz=round(
                                  abs(worst[50][1]) / (2 * pi * 50) * 1e9, 6)))
R["phase"]["fractional_delay_comp"] = comp_rows
# Residual skew after comp = analog delay uncertainty (mux/OTA group-delay
# mismatch + tempco), not filter math. Scenarios:
R["phase"]["residual_skew_scenarios"] = {
    f"resid_{ns}ns": {f"PF{pf}_err_pct": round(phase_err_pct(ns*1e-9, 50, pf), 6)
                      for pf in (0.5, 0.1, 0.05)}
    for ns in (0.1, 1, 5, 20, 50)}
R["phase"]["notes"] = [
    "Filter math is not the limit: order>=3 Lagrange at f/Fs_ch<=0.00244 (2 kHz) leaves sub-urad phase residual; 16-bit coeffs still negligible vs analog skew uncertainty.",
    "Binding term is analog: mux switch + OTA settling group-delay difference between V and I slots vs temperature/amplitude. 5 ns residual => 0.0016% at PF0.1, 50 ns => 0.016% at PF0.1 (still <0.1% class, eats budget at PF0.05).",
    "Harmonics to 2 kHz: uncompensated skew 0.293 deg at 2 kHz (407 ns); after comp same fractional delay applies at all f, residual set by analog uncertainty x harmonic order in phase but power weight fh is small (table).",
    "500 Hz metrology band: harmonics >500 Hz are decimation-filtered for SNDR, but harmonic power/THD metering (if required) needs comp before decimation or wider band -- owner spec question.",
    "Decimation group delay cancels between channels only if demux alignment is exact; off-by-one slot = 407 ns uncompensated (table row 1). RTL/FW test must prove alignment (064 sim 5).",
]

# ---------------------------------------------------------------- 3. crosstalk
# alpha = fraction of previous-channel step appearing as error on this channel.
# 065 measured (CGA Cin16/Cf2 gain8, Cadc20pF, V/I/N=100/10/1 mV, tt):
# CMS+PQ 1 mV ch err 2143 uV out => /8 = 268 uV in, step 99 mV => alpha 2.7e-3.
# Base 90397 uV out => alpha 0.114. Cadc2pF CMS+PQ 9073 uV => alpha 1.15e-2.
xt = {"alpha_from_065": {
        "base_Cadc20pF": round((90397/8) / 99000, 6),
        "CMS_PQ_Cadc20pF": round((2143/8) / 99000, 6),
        "CMS_PQ_DF_Cadc20pF": round((2305/8) / 99000, 6),
        "CMS_PQ_Cadc2pF": round((9073/8) / 99000, 6),
        "caveat": "065 large-step slew FAIL (570 mV err on 100 mV ch) contaminates memory estimate; alpha is an upper-bound indicator, not a clean memory coefficient"},
      "requirements": {}, "scenarios": []}
step_VI = 201e-3 - 20e-3     # Vpk to Ipk adjacent step, worst-case peaks
for target_uV, label in ((0.4, "064 sim1 crosstalk <0.4uVrms on 20mV ch"),
                         (2.0, "0.01% of 20mVpk"), (20.0, "0.1% of 20mVpk")):
    xt["requirements"][label] = dict(alpha_max=target_uV*1e-6/step_VI,
                                     alpha_max_dB=round(20*log10(target_uV*1e-6/step_VI), 1))
for alpha in (0.114, 0.0115, 0.0027, 1e-3, 1e-4, 1e-5, 2.2e-6):
    err_uV = alpha * step_VI * 1e6
    xt["scenarios"].append(dict(alpha=alpha, alpha_dB=round(20*log10(alpha),1),
                                err_on_I_uVpk=round(err_uV,2),
                                err_pct_of_20mVpk=round(err_uV/20000*100,4),
                                after_digital_cal_99pct_uV=round(err_uV*0.01,3),
                                after_digital_cal_99p9pct_uV=round(err_uV*0.001,3)))
# Settling-only alpha: exp(-t/tau), t usable in slot, tau=1/(2pi fcl)
xt["settling_alpha"] = {}
for t_ns in (100, 180, 300):
    for ugb in (7.84, 15.0, 23.5):
        tau = 1 / (2 * pi * ugb * 1e6 / 9)
        xt["settling_alpha"][f"t{t_ns}ns_UGB{ugb}M"] = dict(
            tau_ns=round(tau*1e9,1), alpha=exp(-t_ns*1e-9/tau))
xt["tau_required_ns_for_alpha_2p2e-6"] = {f"t{t}ns": round(t/math.log(1/2.2e-6),1)
                                          for t in (100,180,300)}
xt["charge_injection"] = {
    "uV_per_fC_on_Cs32pF": 1e-15/32e-12*1e6,
    "uV_per_fC_on_Cin16pF": 1e-15/16e-12*1e6,
    "065_implied_systematic": "~9 mV out /8 = 1.125 mV in on Cin16pF => ~18 fC effective (big TG W16/32, no dummies); 1% channel/phase mismatch of 18 fC on 32 pF = 5.6 uV -- dummy switches + smaller TG mandatory",
    "charge_sharing": "parasitic Cp at mux node: alpha~Cp/(Cs+Cp) if node not reset; Cp=0.5pF/Cs32pF=1.54%. CMS reset to Vcm converts this to mismatch/drift term, magnitude unmeasured.",
}
R["crosstalk"] = xt

# ---------------------------------------------------------------- 4. decision
# Areas: 064 CSV + 065 update. Power ESTIMATE ranges from 064 CSV / text.
options = [
 dict(opt="0 Baseline drawn MOS parallel", area=1273599, pwr=(4.77,4.77), pwr_note="measured tt",
      gate_area="FAIL", gate_sndr="FAIL retained (flicker/SC-pin)", scores=dict(area=1,power=2,noise=3,phase=5,requal=5,risk=3)),
 dict(opt="0b Baseline compact MOS parallel", area=687426, pwr=(4.8,4.8), pwr_note="EST",
      gate_area="FAIL", gate_sndr="FAIL retained", scores=dict(area=1,power=2,noise=3,phase=5,requal=4,risk=2)),
 dict(opt="1 CCIA T-cap parallel", area=513426, pwr=(2.4,3.6), pwr_note="EST",
      gate_area="FAIL", gate_sndr="unproven (OTA density)", scores=dict(area=2,power=3,noise=3,phase=5,requal=3,risk=3)),
 dict(opt="2 CT SDM parallel", area=439926, pwr=(1.8,2.4), pwr_note="EST optimistic",
      gate_area="FAIL", gate_sndr="unproven, RC tuning", scores=dict(area=2,power=4,noise=3,phase=5,requal=1,risk=2)),
 dict(opt="5 Cap-share Cs32 parallel", area=406926, pwr=(2.5,3.5), pwr_note="EST",
      gate_area="FAIL (+76,926; fits only if LDO/BG excluded)", gate_sndr="conditional, this budget",
      scores=dict(area=3,power=3,noise=3,phase=5,requal=3,risk=3)),
 dict(opt="3 Mux current PGA+DSM chain", area=323426, pwr=(1.8,2.5), pwr_note="EST 3x clock",
      gate_area="PASS thin (-6,574)", gate_sndr="FAIL retained + settling",
      scores=dict(area=4,power=4,noise=3,phase=3,requal=3,risk=2)),
 dict(opt="6 Mux + cap-share Cs32 (064)", area=249926, pwr=(1.2,2.0), pwr_note="EST",
      gate_area="PASS (-80,074)", gate_sndr="conditional, this budget",
      scores=dict(area=5,power=5,noise=3,phase=3,requal=3,risk=3)),
 dict(opt="6+065 Mux+CGA/CMS/PQ/BG-notch", area=272926, pwr=(1.4,2.4), pwr_note="EST (+PQ buffer)",
      gate_area="PASS (-57,074)", gate_sndr="conditional; slew/injection FAIL retained",
      scores=dict(area=5,power=4,noise=3,phase=3,requal=3,risk=3)),
 dict(opt="6+065+CbM stimulus driver", area=312926, pwr=(1.5,2.6), pwr_note="EST",
      gate_area="PASS thin (-17,074)", gate_sndr="conditional",
      scores=dict(area=4,power=4,noise=3,phase=3,requal=2,risk=2)),
 dict(opt="7 Mux + CCIA chain", area=265426, pwr=(1.5,2.2), pwr_note="EST",
      gate_area="PASS (-64,574)", gate_sndr="unproven (ripple/leakage)",
      scores=dict(area=5,power=4,noise=2,phase=3,requal=2,risk=2)),
]
W = dict(area=0.30, power=0.15, noise=0.20, phase=0.10, requal=0.10, risk=0.15)
for o in options:
    o["vs_keepout"] = o["area"] - int(KEEPOUT)
    o["util_pct"] = round(o["area"]/KEEPOUT*100, 1)
    o["weighted_score"] = round(sum(W[k]*o["scores"][k] for k in W), 2)
R["decision"] = {"weights": W, "options": options,
                 "note": "Scores are judgement (1-5) for ranking only; area/SNDR gates are pass/fail first and override score. All areas/powers ESTIMATE except opt0 power measured tt and drawn-MOS evidence in 064."}

# ---------------------------------------------------------------- 5. floorplan
# Block areas reconciled exactly to 064 option 6 (249,926) + 065 adds (23,000)
# = 272,926. Decomposition: shared 118,926 (064 sec1/3); chain remainder
# 131,000 split as below; mux+AA 2,433 is the arithmetic remainder after
# OTA/aux/switches/comparator/caps/upsize/state-caps -- labelled as such.
blocks = [
 # name, area, shelf, note
 ("Mux+AA (remainder allow.)", 2433, "A", "derived remainder, not sized"),
 ("CMS switches/caps", 3000, "A", "065 EST"),
 ("Cs/Cd/Cf caps 39.5pF", 30395, "A", "39.5pF x 769.5 um2/pF compact pitch (063)"),
 ("OTA core+3x upsize", 37915, "A", "17,915 drawn + 20,000 upsize allow. (064)"),
 ("Aux chop/trim", 25000, "A", "compact EST vs 86,087 drawn sparse"),
 ("Integrator switches", 8000, "A", "compact EST vs 15,052 drawn"),
 ("Per-ch state caps x2 extra", 16928, "A", "2 x 8,464 compact int-cap banks (063)"),
 ("Comparator", 10329, "A", "drawn (063)"),
 ("Bias", 4039, "B", "drawn shared (063)"),
 ("Ref hybrid", 21835, "B", "drawn shared (063)"),
 ("Bandgap footprint", 22398, "B", "EST shared (063)"),
 ("BG in-loop notch", 5000, "B", "065 EST"),
 ("LDO", 48654, "B", "drawn shared (063)"),
 ("Shared resistors", 22000, "B", "EST portion of resbank (064 sec1)"),
 ("PQ class-AB buffer", 15000, "B", "065 EST; placed east under comparator"),
]
assert sum(b[1] for b in blocks) == 272926, sum(b[1] for b in blocks)
assert sum(b[1] for b in blocks if b[2]=="A") == 134000
assert sum(b[1] for b in blocks if b[2]=="B") == 138926

def pack(scale=1.0, gap=4.0, shelf_h=92.0, margin=2.0, channel=12.0):
    """Two-shelf signal-flow packer. Shelf A top (signal), B bottom (shared+PQ).
    Block height = shelf_h, width = area*scale/shelf_h. Returns placements,
    overlaps, bounds violations. Geometry only -- NOT GDS/DRC."""
    placed = []
    yA = margin + shelf_h + channel
    yB = margin
    for shelf, y in (("A", yA), ("B", yB)):
        x = margin
        for name, area, sh, note in blocks:
            if sh != shelf: continue
            w = area * scale / shelf_h
            placed.append(dict(name=name, area_um2=area, shelf=shelf,
                               x=round(x,2), y=round(y,2), w=round(w,2), h=shelf_h,
                               note=note))
            x += w + gap
    overlaps = []
    for i in range(len(placed)):
        for j in range(i+1, len(placed)):
            a, b = placed[i], placed[j]
            eps = 0.05  # um, rounding tolerance for abutting blocks
            if (a["x"]+eps < b["x"]+b["w"] and b["x"]+eps < a["x"]+a["w"] and
                a["y"]+eps < b["y"]+b["h"] and b["y"]+eps < a["y"]+a["h"]):
                overlaps.append([a["name"], b["name"]])
    oob = [p["name"] for p in placed
           if p["x"]+p["w"] > KEEPOUT_W-margin+1e-9 or p["y"]+p["h"] > KEEPOUT_H-margin+1e-9
           or p["x"] < margin-1e-9 or p["y"] < margin-1e-9]
    right = {s: round(max(p["x"]+p["w"] for p in placed if p["shelf"]==s),2) for s in "AB"}
    return placed, overlaps, oob, right

placed, overlaps, oob, right = pack()
sens = []
for scale in (1.0, 1.1, 1.2, 330000/272926):
    for gap in (0.0, 4.0, 8.0):
        _, ov, ob, rt = pack(scale=scale, gap=gap)
        sens.append(dict(area_scale=round(scale,4), gap_um=gap,
                         shelfA_right_um=rt["A"], shelfB_right_um=rt["B"],
                         fits=not ob and not ov, oob=ob))
R["floorplan"] = {
    "keepout_um": [KEEPOUT_W, KEEPOUT_H], "keepout_um2": int(KEEPOUT),
    "total_block_area_um2": 272926, "utilization_pct": round(272926/KEEPOUT*100,2),
    "spare_um2": int(KEEPOUT)-272926,
    "shelf_h_um": 92, "routing_channel_um": 12, "margin_um": 2, "gap_um": 4,
    "shelfA_area": 134000, "shelfB_area": 138926,
    "shelfA_occupancy_pct": round(134000/(KEEPOUT_W*92)*100,1),
    "shelfB_occupancy_pct": round(138926/(KEEPOUT_W*92)*100,1),
    "placed": placed, "overlaps": overlaps, "out_of_bounds": oob,
    "shelf_right_edge_um": right,
    "sensitivity": sens,
    "shelf_scale_limit_gap4": {
        "A": round((KEEPOUT_W-4-7*4)*92/134000, 3),
        "B": round((KEEPOUT_W-4-6*4)*92/138926, 3),
        "note": "uniform area scale at which this shelf assignment overflows (gap 4 um); repack/spill required beyond"},
    "density_note": ("Block rectangles assume 064/065 compact estimates already include "
                     "block-internal routing/whitespace and dummy/guard overhead. Poly/COMP "
                     "density inside blocks is UNKNOWN (no device layout); GF180 COMP <=70% "
                     "global rule (Mission 039) cannot be checked from rectangles. Shelf "
                     "occupancy ~88-92% leaves inter-block routing only in the 12 um channel "
                     "plus east spare; if compact-MOS estimates are device-only, fit fails. "
                     "Area breakeven scale = 1.209x; shelf packing (this assignment) breaks "
                     "earlier -- see sensitivity."),
    "honest_label": "Floorplan geometry proof only. NOT GDS, NOT DRC, NOT LVS, NOT PEX, no fills drawn.",
}

# SVG, no fills (stroke only), labels + dimensions
def svg():
    S = 0.62                      # px per um
    Wpx, Hpx = KEEPOUT_W*S+70, KEEPOUT_H*S+110
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wpx:.0f}" height="{Hpx:.0f}" '
           f'viewBox="0 0 {Wpx:.0f} {Hpx:.0f}" font-family="monospace">',
           '<rect x="0" y="0" width="100%" height="100%" fill="white"/>',
           f'<text x="35" y="22" font-size="15">Mission 066 mux AFE floorplan geometry — 1650x200 um keepout, blocks 272,926 um2 EST (82.7%), NO FILLS, not GDS/DRC</text>']
    ox, oy = 35, 40
    def X(x): return ox + x*S
    def Y(y): return oy + (KEEPOUT_H - y)*S   # flip: shelf A on top
    out.append(f'<rect x="{X(0):.1f}" y="{Y(KEEPOUT_H):.1f}" width="{KEEPOUT_W*S:.1f}" '
               f'height="{KEEPOUT_H*S:.1f}" fill="none" stroke="black" stroke-width="2"/>')
    for p in placed:
        out.append(f'<rect x="{X(p["x"]):.1f}" y="{Y(p["y"]+p["h"]):.1f}" width="{p["w"]*S:.1f}" '
                   f'height="{p["h"]*S:.1f}" fill="none" stroke="#333" stroke-width="1.2"/>')
        cx, cy = X(p["x"]+p["w"]/2), Y(p["y"]+p["h"]/2)
        words = p["name"].split()
        lines, cur = [], ""
        for wd in words:
            if len(cur)+len(wd)+1 > max(8, int(p["w"]*S/6.2)): lines.append(cur); cur = wd
            else: cur = (cur+" "+wd).strip()
        lines.append(cur)
        for i, ln in enumerate(lines[:4]):
            out.append(f'<text x="{cx:.1f}" y="{cy+(i-(len(lines[:4])-1)/2)*11:.1f}" '
                       f'font-size="9.5" text-anchor="middle">{ln}</text>')
        out.append(f'<text x="{cx:.1f}" y="{Y(p["y"])+12:.1f}" font-size="8.5" '
                   f'text-anchor="middle" fill="#555">{p["area_um2"]:,}</text>')
    # routing channel + spare annotation
    out.append(f'<text x="{X(820):.0f}" y="{Y(100)+3:.0f}" font-size="10" text-anchor="middle" fill="#555">'
               f'12 um routing channel — shelf A right edge {right["A"]} um, shelf B {right["B"]} um, east spare = routing/decap</text>')
    out.append(f'<text x="35" y="{Hpx-28:.0f}" font-size="11">Signal flow west→east (shelf A): mux → CMS → Cs/Cd/Cf → OTA → aux → switches → state caps → comparator; PQ buffer shelf B east.</text>')
    out.append(f'<text x="35" y="{Hpx-10:.0f}" font-size="11">Areas ESTIMATE from 064/065. Overlaps: {len(overlaps)}; out-of-bounds: {len(oob)}. Density inside blocks unknown.</text>')
    out.append('</svg>')
    return "\n".join(out)

with open(os.path.join(RES, "floorplan066.svg"), "w") as f: f.write(svg())
with open(os.path.join(RES, "mux066_results.json"), "w") as f: json.dump(R, f, indent=1)

def dump_csv(name, rows):
    if not rows: return
    keys = list(rows[0].keys())
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

dump_csv("noise_budget066.csv", scen)
dump_csv("phase_comp066.csv", phase_rows)
dump_csv("crosstalk066.csv", xt["scenarios"])
dump_csv("decision_matrix066.csv",
         [{k: o[k] for k in ("opt","area","vs_keepout","util_pct","pwr_note",
                             "gate_area","gate_sndr","weighted_score")} |
          {"pwr_mW": f'{o["pwr"][0]}-{o["pwr"][1]}'} for o in options])
dump_csv("floorplan066.csv", placed)

# ---------------------------------------------------------------- summary
n = R["noise"]; nom = scen[1]
md = f"""# Mission 066 slice C — mux noise + layout proof + decision

2026-12-25. Analysis/behavioral only, production HOLD, no push.
Inputs: Mission 064 `AFE_TOPOLOGY_ANALYSIS_064.md` + CSV, Mission 065
`PAPERS_065_REPORT.md`. **All derived numbers are ESTIMATE/arithmetic, not
transistor sim, not layout.** Retained FAILs unchanged: flicker fnoicor=1,
20 mV SNDR, tran-noise, large-step slew, charge injection, below-GND CM,
POR42, sensor/referral freezes. Script: `scripts/mux_noise_layout066.py`;
results: `results/mux066_results.json` + CSVs + `floorplan066.svg` (no fills).

## 1. Mux noise budget @20 mVpk, SNDR 85 dB, 500 Hz

- Budget verified: nd ≤ 20mV/√2 / 10^(85/20) = **{n['nd_budget_uVrms']:.3f} µVrms**
  ({n['flat_density_budget_nV_rtHz']:.1f} nV/√Hz flat, brickwall 500 Hz; OSR {OSR:.0f}).
  Mux preserves Fs/ch 819.2 kHz only if total clock 2.4576 MHz (slot 407 ns) holds.
- kT/C differential @105 °C: Cs32 pF = **{ktc_uV(32):.3f} µVrms** (79% of budget
  in voltage, 63% of power); Cs16 = {ktc_uV(16):.3f} (alone >budget), Cs48 =
  {ktc_uV(48):.3f}, Cs64 = {ktc_uV(64):.3f}. Single-ended Cs16 = {ktc_uV(16,False):.3f}
  at CMRR cost. kT/C already includes switch-noise folding — Ron noise not added again.
- OTA white, sampled/aliased (model: gain 8, NG/G=1.125, fcl=UGB/9, per-sample
  var (en·1.125)²·(π/2)fcl averaged over OSR): alias power factor π·fcl/Fs_ch
  = 3.34 at UGB 7.84 MHz ss105 (fcl 0.87 MHz). en=8 nV/√Hz → 0.367 µVrms sampled
  vs 0.179 continuous-only. **en ceiling ≈ {n['en_ceiling']['en_max_nV_rtHz_at_UGB7p84M']:.1f} nV/√Hz**
  at UGB 7.84 MHz with nominal other terms; upsizing OTA for 3× clock raises fcl
  and alias factor, so en must fall via gm/power or budget breaks (en8 @UGB15M
  scenario total {scen[2]['total_uV']:.3f} µV, {scen[2]['verdict']}).
- Flicker: cap-share/CGA refers OTA noise ×1.125 to input vs /8 behind resistive
  PGA×8 — **9× (19.1 dB) more exposure; chopping must supply it.** Ideal-chop
  residual is small (en8, fc10 kHz, fchop 409.6 kHz → ~0.03 µV) but that is a
  lower bound: ripple/injection/settling set the real residual and **fnoicor=1
  FAIL is retained** — this arithmetic does not retire it. Tran-noise/PSS+PNOISE
  (064 sim 3) still decisive.
- Nominal RSS scenario (en8, UGB7.84M, flicker resid 0.10, ripple 0.10,
  xtalk 0.05, quant 0.08, DAC/ref 0.10 µV allocations): **{nom['total_uV']:.3f} µVrms,
  SNDR20 {nom['sndr20_dB']:.1f} dB, margin {nom['margin_dB']:.2f} dB — PASS(est) only.**
  en12 fails ({scen[4]['total_uV']:.3f} µV), Wang-density en19 fails hard
  ({scen[5]['total_uV']:.3f} µV). Residual allowance after nominal ≈
  {n['en_ceiling']['residual_allowance_after_nominal_uV']:.3f} µVrms for everything unmodelled.
- Anti-alias open: SC input aliases sensor noise near Fs_ch harmonics into
  500 Hz (no inherent AA unlike CT); AA network unsized, mux+AA area allowance
  is only the 2,433 µm² remainder (see §4).

## 2. Phase compensation, sequential V/I sampling

- Skew 407 ns (V–I) = 0.00732° @50 Hz, 0.293° @2 kHz; 814 ns (V–N) double.
  Uncompensated power error @50 Hz, 407 ns: PF0.5 {phase_err_pct(SLOT,50,0.5):.4f}%,
  PF0.1 {phase_err_pct(SLOT,50,0.1):.4f}%, PF0.05 {phase_err_pct(SLOT,50,0.05):.4f}%.
- Fractional-delay comp (delay = 1/3 sample @819.2 kHz): Lagrange order ≥3,
  even 16-bit coefficients, leaves sub-µrad phase residual to 2 kHz — **filter
  math is not the limit** (full table in JSON). Binding term is analog
  group-delay mismatch/tempco between slots: 5 ns residual → 0.0016% @PF0.1;
  50 ns → 0.016% @PF0.1. Harmonic power error after comp scales the same way;
  uncompensated harmonic terms are in JSON (fh=5%, PFh=0.1, h=40 worst ≈
  {min(r['err_pct_of_fundamental'] for r in R['phase']['harmonic_power_err'] if r['harmonic']==40):.4f}% of fundamental).
- Risks: demux off-by-one slot reintroduces full 407 ns; harmonics >500 Hz need
  comp before decimation if harmonic power is metered (owner spec question).

## 3. Crosstalk / memory — binding analog risk

- From 065 (CGA gain8, Cadc20 pF, tt): alpha = error/step ≈ base 0.114,
  **CMS+PQ 0.0027**, CMS+PQ+DF 0.0029, Cadc2 pF 0.0115. Caveat: 065 large-step
  slew FAIL contaminates these — upper-bound indicators, not clean coefficients.
- Requirement (064 sim 1): <0.4 µVrms on 20 mV ch with 181 mV V–I step ⇒
  **alpha < 2.2e-6 (−113 dB)**; 0.1%-of-20 mV ⇒ alpha < 1.1e-4. At alpha=0.0027
  error = {0.0027*181*1000:.0f} µVpk on I (2.4% of 20 mVpk); digital cal removing 99%
  leaves 4.9 µV, 99.9% leaves 0.49 µV — cal alone does not close it unless
  alpha is stable to <0.1% over temp/amplitude (unproven).
- Settling-only alpha=exp(−t/τ): t=180 ns, UGB7.84M (τ183 ns) → 0.37; UGB23.5M
  (τ61 ns) → 0.052. Pure settling cannot reach 2.2e-6 in-slot (needs τ<13.8 ns
  @180 ns) — **CMS/AZ reset + per-channel state caps + PQ must break memory
  structurally**, and that is exactly what 065 showed partially (90 mV→2.1 mV)
  but not to metrology level. Injection: 31 µV/fC on Cs32 pF; 065-implied
  ~18 fC systematic ⇒ dummy switches/smaller TG mandatory. Charge sharing
  Cp0.5 pF/Cs32 pF = 1.54% if mux node unreset.

## 4. Floorplan geometry proof (1650×200 µm, no fills)

- Blocks reconciled exactly: 064 option 6 249,926 + 065 adds 23,000
  (CMS 3k + PQ 15k + BG notch 5k) = **272,926 µm², 82.7% of 330k keepout,
  spare 57,074 µm².** Decomposition in `floorplan066.csv`; mux+AA 2,433 µm² is
  an arithmetic remainder, not a sized block — flag.
- Two-shelf packer (shelf h 92 µm, 12 µm routing channel, 2 µm margins, 4 µm gaps; 2+92+12+92+2=200):
  shelf A signal 134,000 µm² (occupancy {R['floorplan']['shelfA_occupancy_pct']}%, right edge
  {right['A']} µm), shelf B shared+PQ 138,926 µm² ({R['floorplan']['shelfB_occupancy_pct']}%, right edge
  {right['B']} µm). **Overlaps {len(overlaps)}, out-of-bounds {len(oob)}** at scale 1.0/gap 4 µm.
  Sensitivity (JSON): area breakeven 1.209×, but this shelf assignment overflows
  at uniform scale ~1.07× (shelf B) / 1.11× (shelf A) — repacking/spill to east
  spare needed well before area breakeven.
- **Honest label: geometry proof only — NOT GDS/DRC/LVS/PEX.** Rectangles assume
  compact estimates include internal routing/whitespace/dummies/guards; poly/COMP
  density inside blocks unknown (GF180 COMP ≤70% global, Mission 039, unchecked).
  Shelf occupancy 88–92% leaves inter-block routing only in channel + east spare.
  If aux 25k / switches 8k compact estimates (vs 86k/15k drawn) miss, fit claim
  weakens first here. Parallel cap-share 406,926 µm² = 123% of keepout — geometry
  impossible without keepout repartition, no packer needed.

## 5. Decision matrix (gates first, score second)

| Option | Area µm² EST | vs 330k | Power mW | Area gate | Score/5 |
|---|---:|---:|---|---|---:|
""" + "\n".join(
    f"| {o['opt']} | {o['area']:,} | {o['vs_keepout']:+,} | {o['pwr'][0]}–{o['pwr'][1]} {o['pwr_note']} | {o['gate_area']} | {o['weighted_score']} |"
    for o in options) + f"""

Weights area .30 / noise .20 / risk .15 / power .15 / phase .10 / requal .10;
scores judgement only, gates override. **Recommendation unchanged from 064/065:
mux + cap-share/CGA (272,926 µm² EST, ~1.4–2.4 mW EST) is the only family that
fits with margin; approve it for the next simulation slice, not production.**
Conditions before any fit/SNDR claim: (1) per-channel gain (V~1) + class-AB PQ +
dummy-switch CGA rerun closing slew/injection (065 next slice); (2) tran-noise
fnoicor=1 closure ≤0.795 µVrms ss105 with margin; (3) crosstalk alpha measured
clean (no slew contamination) vs 2.2e-6 / cal-stability proof; (4) compact-MOS
floorplan proof with fill DRC/LVS for aux/switches (064 sim 7); (5) AA network
sizing. Owner gates still: simultaneous-sampling semantics change, sensor source
impedance/kickback, LDO/BG inside keepout?, harmonic-power metering requirement.
"""
with open(os.path.join(ROOT, "SUMMARY_066_MUX_LAYOUT.md"), "w") as f: f.write(md)
print(json.dumps({"nd_budget_uV": round(nd_budget*1e6,4), "nominal_total_uV": nom["total_uV"],
                  "nominal_sndr20_dB": nom["sndr20_dB"], "en_max_nV": en_max,
                  "floorplan_overlaps": overlaps, "oob": oob, "right": right,
                  "sens_fits": [(s["area_scale"], s["gap_um"], s["fits"]) for s in sens]}, indent=1))
