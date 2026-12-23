#!/usr/bin/env python3
"""MISSION015 PGA analysis: MOS packet DAC fits, sampled trim servo model
(behavioral, plant = 014/015 measured), SNDR full-precision recompute.
No ngspice. Labels [M] measured [E] estimate [P] proposal [U] unknown."""
import json, math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
rng = np.random.default_rng(15)

req = json.loads((HERE / "results_req.json").read_text())
zero = json.loads((HERE / "results_zero.json").read_text())
ext = json.loads((HERE / "results_ext.json").read_text())
cell = json.loads((HERE / "results_cell.json").read_text())
ledger = json.loads((HERE / "ledger.json").read_text())
pts = {}
for r in req + zero + ext:
    pts.setdefault(r["corner"], []).append((r["qnom_fC"], r["qeff_fC"], r["name"],
                                            r["drift_uV_per_us"], r["swing_mV"]))
DRIFT0 = {"tt27": 523.7, "ss125": 149.94, "ffm40": 451.17, "ssm40": -130.05}
SENS = {"tt27": 102.29716520039102, "ss125": 102.10752688172042,
        "ffm40": 102.34213098729228, "ssm40": 102.3284457478006}
QREQ = {k: DRIFT0[k] / SENS[k] for k in DRIFT0}

# ---- DAC transfer fits Qeff = a*Qnom + b per corner (ff: 1 pt, b:=0 assumed)
fits = {}
for c, ps in pts.items():
    x = np.array([p[0] for p in ps]); y = np.array([p[1] for p in ps])
    if len(ps) >= 2:
        a, b = np.polyfit(x, y, 1)
        resid = y - (a * x + b)
    else:
        a, b, resid = float(y[0] / x[0]), 0.0, np.array([0.0])
    fits[c] = dict(a=float(a), b_fC=float(b), n_pts=len(ps),
                   fit_resid_fC=[round(float(r), 5) for r in resid],
                   cp_eff_fF=float((a - 1) * 20.0))
    print(c, "pts", [(p[2], p[0], p[1]) for p in ps],
          f"a={a:.5f} b={b:+.5f}fC Cp~{(a-1)*20:.2f}fF resid={resid}")

# ---- DAC code sizing: 10b, Vdac -150..+350mV, Ccomp 20fF
LSB_V = 0.500 / 1023; LSB_Q = 20.0 * LSB_V
print(f"\nDAC LSB {LSB_V*1e3:.4f} mV, {LSB_Q:.5f} fC nominal")
codes = {}
for c in ("tt27", "ss125", "ffm40", "ssm40"):
    a, b = fits[c]["a"], fits[c]["b_fC"]
    qnom_req = (QREQ[c] - b) / a
    swing_req = qnom_req / 20.0
    code_f = (swing_req + 0.150) / LSB_V
    code = int(round(code_f))
    swing_q = -0.150 + code * LSB_V
    qeff_q = a * 20.0 * swing_q + b
    resid_drift = DRIFT0[c] - SENS[c] * qeff_q
    codes[c] = dict(qnom_req_fC=qnom_req, swing_req_mV=swing_req*1e3,
                    code=code, code_frac=code_f, swing_quant_mV=swing_q*1e3,
                    qeff_quant_fC=qeff_q, resid_drift_uV_per_us=resid_drift,
                    excursion_20ms_mV=resid_drift*20.0,
                    qeff_range_fC=[a*-3.0+b, a*7.0+b],
                    headroom_low_fC=QREQ[c]-(a*-3.0+b),
                    headroom_high_fC=(a*7.0+b)-QREQ[c],
                    eff_lsb_fC=a*LSB_Q,
                    quant_resid_max_uV_per_us=SENS[c]*a*LSB_Q/2)
    print(c, {k: (round(v, 4) if isinstance(v, float) else v)
              for k, v in codes[c].items()})

# ---- Servo model (behavioral)
A_NOM = 1.11  # controller assumed slope
def quant_code(swing_V):
    code = int(np.clip(round((swing_V + 0.150) / LSB_V), 0, 1023))
    return code, -0.150 + code * LSB_V

def acquire(corner, swing0, mu=0.85, n_obs=5, tobs_us=78.125, sig_r=0.3):
    """Blanked acquisition: observe resid drift tobs, reset output, update.
    Plant a/b measured (ff b=0 assumed). Returns trace."""
    a, b = fits[corner]["a"], fits[corner]["b_fC"]
    swing = swing0; trace = []
    for k in range(n_obs):
        code, swing_q = quant_code(swing)
        qeff = a * 20.0 * swing_q + b
        r = DRIFT0[corner] - SENS[corner] * qeff
        trace.append(dict(obs=k, code=code, swing_mV=swing_q*1e3,
                          resid_uV_per_us=r, excursion_mV=r*tobs_us/1000.0))
        r_est = r + rng.normal(0, sig_r)
        swing = swing + mu * r_est / (SENS[corner] * A_NOM * 20.0)  # fractional state retained
    code, swing_q = quant_code(swing)
    r_final = DRIFT0[corner] - SENS[corner] * (a * 20.0 * swing_q + b)
    trace.append(dict(obs=n_obs, code=code, swing_mV=swing_q*1e3,
                      resid_uV_per_us=r_final, excursion_mV=r_final*tobs_us/1000.0))
    return trace

print("\nAcquisition from tt-ideal swing +255.97mV (worst-case default), mu=0.85, "
      "8 chop cycles/obs, sig_r=0.3uV/us:")
acq = {}
for c in ("tt27", "ss125", "ffm40", "ssm40"):
    acq[c] = acquire(c, 0.25597)
    print(c, " ".join(f"[{t['code']}]r={t['resid_uV_per_us']:+.2f}" for t in acq[c]),
          f"max_exc={max(abs(t['excursion_mV']) for t in acq[c]):.1f}mV")
print("Acquisition from mid-span swing +100mV:")
acq_mid = {}
for c in ("tt27", "ss125", "ffm40", "ssm40"):
    acq_mid[c] = acquire(c, 0.100)
    print(c, " ".join(f"[{t['code']}]r={t['resid_uV_per_us']:+.2f}" for t in acq_mid[c]),
          f"max_exc={max(abs(t['excursion_mV']) for t in acq_mid[c]):.1f}mV")

def track(ramp_C_per_min, minutes=30.0, mu=0.7, kx=0.5, T=0.020):
    """In-service ss plant, T from -40C ramp, update/mains cycle.
    d0(T) linear interp ss-40..ss125 [E]; S=102.33 const.
    Servo: fractional swing state (NOT requantised: requantising creates
    deadband, resid<=1.1uV/us never moves code), update on drift estimate
    r_est=(x-x_prev)/T plus offset feedback kx*x/T (code dithering bounds
    absolute offset; drift-only control walks off at quantisation resid).
    x=output mean offset mV (signal cancelled by synchronous mains mean)."""
    a, b = fits["ssm40"]["a"], fits["ssm40"]["b_fC"]
    slope_d0 = (149.94 - (-130.05)) / 165.0
    swing = codes["ssm40"]["swing_quant_mV"] / 1e3
    x = 0.0; x_prev = 0.0; max_x = 0.0; max_r = 0.0; toggles = 0; prev_code = None
    n = int(minutes * 60 / T)
    for k in range(n):
        temp = min(-40.0 + ramp_C_per_min * (k * T / 60.0), 125.0)
        d0 = -130.05 + slope_d0 * (temp + 40.0)
        code, swing_q = quant_code(swing)
        if prev_code is not None and code != prev_code: toggles += 1
        prev_code = code
        r = d0 - 102.33 * (a * 20.0 * swing_q + b)
        x += r * T * 1000.0  # mV per mains cycle
        max_x = max(max_x, abs(x)); max_r = max(max_r, abs(r))
        r_est = (x - x_prev) / (T * 1000.0) + rng.normal(0, 0.05)
        x_prev = x
        swing += (mu * r_est + kx * x / (T * 1000.0)) / (102.33 * A_NOM * 20.0)
    return dict(ramp_C_per_min=ramp_C_per_min, minutes=minutes, mu=mu, kx=kx,
                max_abs_offset_mV=max_x, max_abs_resid_uV_per_us=max_r,
                code_changes=toggles, final_code=quant_code(swing)[0],
                final_offset_mV=x)

print("\nIn-service tracking (ss plant -40->125C):")
trk = [track(1.0, 165.0), track(10.0, 16.5), track(0.0, 30.0)]
for t in trk: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in t.items()})

# ---- SNDR full precision (014 noise pga_nd reused, packet kT/C updated)
noise014 = {r["name"]: r for r in json.loads(
    (REC / "mission014/pga/results_noise.json").read_text())}
# tt/ss125 f0 + tt f1 from 012 via 014 report table (pga_nd uV)
pga_nd = {("tt27", 0): 0.527, ("tt27", 1): 0.714,
          ("ss125", 0): 0.642, ("ss125", 1): noise014["n1_ss125_fnoicor1"]["pga_nd_est_uV"],
          ("ssm40", 0): noise014["n2_ssm40_fnoicor0"]["pga_nd_est_uV"],
          ("ssm40", 1): noise014["n3_ssm40_fnoicor1"]["pga_nd_est_uV"],
          ("ffm40", 1): noise014["n4_ffm40_fnoicor1"]["pga_nd_est_uV"]}
ADC_ND = 3.25 / 8.0
PKT_ND_31 = 0.140  # 013 estimate at Ccomp31fF
pkt_nd = PKT_ND_31 * math.sqrt(22.2 / 31.0)  # eff cap incl Cp~2.2fF [E]
sig_rms_uV = 20.0 / math.sqrt(2) * 1000.0
total_max_85 = sig_rms_uV / 10 ** (85 / 20)
pga_max = math.sqrt(total_max_85**2 - ADC_ND**2 - pkt_nd**2)
print(f"\nSNDR: sig {sig_rms_uV:.3f}uVrms total_max@85dB {total_max_85:.6f}uV "
      f"adc {ADC_ND:.5f} pkt_kTC {pkt_nd:.5f} pga_nd_max {pga_max:.6f}uV")
sndr = {}
for (c, f1), nd in sorted(pga_nd.items()):
    tot = math.hypot(nd, ADC_ND, pkt_nd)
    s = 20 * math.log10(sig_rms_uV / tot)
    row = dict(pga_nd_uV=nd, total_nd_uV=tot, sndr20_dB=s,
               margin_dB=s - 85.0,
               pga_nd_reduction_pct=max(0.0, (1 - pga_max / nd) * 100))
    # flicker-excess / WL / fchop levers where f0 known
    if f1 == 1 and (c, 0) in pga_nd:
        f0 = pga_nd[(c, 0)]
        excess = math.sqrt(max(nd**2 - f0**2, 0))
        row["flicker_excess_uV"] = excess
        if pga_max > f0:
            tgt_ex = math.sqrt(pga_max**2 - f0**2)
            row["wl_factor_needed"] = (excess / tgt_ex) ** 2
            # fchop: nd^2 = f0^2 + excess^2*(102.4/fchop_kHz)
            row["fchop_kHz_needed"] = 102.4 * excess**2 / (pga_max**2 - f0**2)
    sndr[f"{c}_fnoicor{f1}"] = row
    print(c, f"f{f1}", {k: round(v, 4) for k, v in row.items()})

# ---- leakage / hold arithmetic from cell c1
c1 = [r for r in cell if r["name"].startswith("c1")][0]
# decay 12->102us on Ceff~22.2fF
dv = (c1["ctop_float_102us_V"] - c1["ctop_float_12us_V"])
i_leak_pA = abs(22.2e-15 * dv / 90e-6) * 1e12
print(f"\nhold c1: float decay {dv*1e3:.3f}mV/90us -> I_leak~{i_leak_pA:.3f}pA ss125; "
      f"Q loss in normal 0.2us gap {i_leak_pA*0.2/1000:.5f}fC; "
      f"pause budget for 0.005fC: {0.005/(i_leak_pA/1000):.2f}us beyond gap")
print(f"packet drive power est: 15fF gate * Vdd^2 * 102.4kHz = "
      f"{15e-15*3.3**2*102400*1e9:.1f}nW tt [E]")

out = dict(schema="mission015/pga/1.0",
           budget=dict(cap_ngspice=18, spent=len(ledger),
                       invalid_deck_sims=8,
                       note="r1-r4 write-vector fail + q1-q4 missing-Vdd deck bug; "
                            "s/z/e/c1 valid (10), c2 startup cell invalid .ic/uic artifact"),
           ledger=ledger, fits=fits, dac=dict(ccomp_fF=20.0, swing_range_mV=[-150, 350],
                                              qnom_range_fC=[-3.0, 7.0], bits=10,
                                              lsb_mV=LSB_V*1e3, lsb_fC=LSB_Q),
           codes=codes, acquisition_from_tt_code=acq, acquisition_from_mid=acq_mid,
           tracking=trk, sndr=dict(pkt_nd_uV=pkt_nd, adc_nd_uV=ADC_ND,
                                   total_max_85_uV=total_max_85, pga_nd_max_uV=pga_max,
                                   rows=sndr),
           hold_leakage=dict(i_leak_pA_ss125=i_leak_pA, cell=c1),
           tran_valid=req + zero + ext, cell=cell)
(HERE / "results.json").write_text(json.dumps(out, indent=1))
print("\nwrote results.json")
