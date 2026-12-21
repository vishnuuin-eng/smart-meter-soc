"""B extraction redesign -- analytic model. SYNTHETIC / labelled constants only.

Offline only: no ngspice, no live runs, no MC draws.  Two kinds of numbers:
  [M] constants transcribed from continuous-b-triple-exec/REPORT.md (Phase 1
      FAIL, 28/177) and continuous-b-redesign/REPORT.md -- existing evidence.
  [S] synthetic constructions proving extraction identities / mutant failure.
Nothing here is a new circuit measurement.

Redesign in one line: gate the quasi-static asymptote DIRECTLY at the
operating amplitude (1x), subtracting only an independently measured offset
term s*K*Vos_follower, where K is validated by known injected offset --
never by amplitude extrapolation, which Phase 1 showed is invalid because
q is not amplitude-proportional (fixed + level-dependent parts).
"""
from __future__ import annotations

# ---- limits, unchanged -----------------------------------------------------
LIM_Q_UV = 500.0          # G1 quasi-static asymptote
LIM_D_UV = 500.0          # G2 dynamic settling
LIM_SIGMA_TT_MV = 0.70    # G3 offset sigma, LEGACY (SC-op) scale, see below
TAIL_LIM_UV = 50.0
DISC_LIM_UV = 50.0

# ---- Vos definitions (the conflation fix) ----------------------------------
# Follower deck: input-referred Vos_fol [mV].
# SC deck op print: output DC offset Voff_sc [mV] = NG * Vos_fol with
# NG = 1 + Cs/Cf = 1.5 (r = Cs/Cf = 0.5).  Phase 1 measured ratio
# Vos_fol / Voff_sc = 0.667 wherever |Vos| was large [M].  Calling Voff_sc
# "Vos" conflated the two; every quantity below names its scale.
NG = 1.5
K_SC_UV_PER_MV = 666.7                    # per mV of Voff_sc  [M slope]
K_FOL_UV_PER_MV = K_SC_UV_PER_MV * NG     # = 1000.05 per mV of Vos_fol [D]

def vos_fol_from_sc(voff_sc_mv: float) -> float:
    return voff_sc_mv / NG

def voff_sc_from_fol(vos_fol_mv: float) -> float:
    return vos_fol_mv * NG

# Sigma gate equivalence: rescaling the quantity AND the limit by 1/NG is
# the same physical gate.  Rescaling only the quantity would silently
# rescue retained FAILs -- forbidden.  Primary gate stays legacy-scale.
LIM_SIGMA_TT_FOL_MV = LIM_SIGMA_TT_MV / NG        # 0.4667 mV follower scale
SIGMA_COLD_CANDIDATE_SC_MV = 0.93                 # [P] prior proposal sec.5
SIGMA_COLD_CANDIDATE_FOL_MV = SIGMA_COLD_CANDIDATE_SC_MV / NG   # 0.62 mV

# Retained FAILs, legacy scale [M]: tt sigma 0.720 > 0.70; cold sigma
# 0.954 > 0.93 candidate.  Follower equivalents fail identically.
SIGMA_TT_SC_MV = 0.720
SIGMA_COLD_SC_MV = 0.954

# ---- Phase 1 measured rows [M] (uV unless noted) ---------------------------
# legacy, Q_amp, Q_K0_followerVos, Q_K0_scVos(dual), D, Vos_fol_mV
PHASE1 = {
    "F5_tt":     dict(legacy=23.2,   q_amp=65.1,   q_k0_fol=28.4,   q_k0_sc=28.7,   d=9.0,  vos_fol=-0.001),
    "F5_cold":   dict(legacy=24.1,   q_amp=14.8,   q_k0_fol=31.2,   q_k0_sc=33.3,   d=10.8, vos_fol=-0.006),
    "F5_hot":    dict(legacy=696.4,  q_amp=349.0,  q_k0_fol=676.5,  q_k0_sc=675.9,  d=18.7, vos_fol=+0.002),
    "candB_tt":  dict(legacy=108.7,  q_amp=20.1,   q_k0_fol=118.2,  q_k0_sc=119.0,  d=8.1,  vos_fol=-0.002),
    "candB_cold":dict(legacy=276.9,  q_amp=15.3,   q_k0_fol=78.2,   q_k0_sc=36.8,   d=12.2, vos_fol=-0.301),
    "candB_hot": dict(legacy=2436.1, q_amp=1875.0, q_k0_fol=2184.1, q_k0_sc=2092.0, d=67.2, vos_fol=+0.277),
    "C05_tt":    dict(legacy=24.1,   q_amp=65.2,   q_k0_fol=28.1,   q_k0_sc=28.4,   d=9.8,  vos_fol=-0.001),
    "C05_cold":  dict(legacy=416.9,  q_amp=15.0,   q_k0_fol=127.4,  q_k0_sc=34.3,   d=9.6,  vos_fol=-0.442),
    "C05_hot":   dict(legacy=26.2,   q_amp=84.2,   q_k0_fol=26.0,   q_k0_sc=25.5,   d=12.3, vos_fol=+0.002),
}

# ---- extraction primitives --------------------------------------------------
def parity_signs(n: int = 8) -> list[int]:
    return [+1 if j % 2 == 0 else -1 for j in range(n)]

def q_direct(e_long_1x_uv, vos_fol_mv, k_uv_per_mv=K_FOL_UV_PER_MV):
    """PRIMARY G1 extraction. e_long at operating amplitude only.

    q_j = e_j(t_long, 1x) - s_j*K*Vos_fol.  q_op(1x) by construction
    contains finite-gain, level-dependent gain-collapse and fixed
    charge-injection asymptote error at the real operating levels --
    all of which are genuine asymptote error and must be gated, not
    decomposed away.  No amplitude assumption anywhere."""
    s = parity_signs(len(e_long_1x_uv))
    return [e - sj * k_uv_per_mv * vos_fol_mv for e, sj in zip(e_long_1x_uv, s)]

def q_direct_sc_scale(e_long_1x_uv, voff_sc_mv):
    """Same extraction in legacy scale (MC decks carry Voff_sc from op)."""
    s = parity_signs(len(e_long_1x_uv))
    return [e - sj * K_SC_UV_PER_MV * voff_sc_mv for e, sj in zip(e_long_1x_uv, s)]

def dynamic_d(e_sample_uv, e_long_uv):
    """G2: d_j = e_j(t_sample) - e_j(t_long), same deck, same amplitude."""
    return [a - b for a, b in zip(e_sample_uv, e_long_uv)]

def q_amplitude_mutant(e1_uv, e05_uv):
    """RETIRED Phase-1 amplitude solve q=2(e1-e05).  Kept only so tests can
    prove it fails: it assumes q proportional to amplitude and attributes
    every amplitude-independent term to offset."""
    return [2.0 * (a - b) for a, b in zip(e1_uv, e05_uv)]

def k_from_injection(e_plus_uv, e_minus_uv, dv_inj_mv=1.0):
    """K validation by known series input offset +/-dv_inj at 1x, same
    levels/corner/subject.  Per parity: e(+dv)-e(-dv) = s_j*K*(2 dv);
    q_op cancels to first order (same operating levels), Vos cancels.
    Returns (K per parity list, mean K)."""
    s = parity_signs(len(e_plus_uv))
    ks = [sj * (ep - em) / (2.0 * dv_inj_mv)
          for ep, em, sj in zip(e_plus_uv, e_minus_uv, s)]
    return ks, sum(ks) / len(ks)

def injection_midpoint_resid(e_plus_uv, e_minus_uv, e_base_uv):
    """Linearity fence: (e(+dv)+e(-dv))/2 - e_base.  Large => K is not a
    well-defined local slope at these levels => fail closed."""
    return [(ep + em) / 2.0 - eb
            for ep, em, eb in zip(e_plus_uv, e_minus_uv, e_base_uv)]

def amplitude_diagnostic(e_by_amp: dict) -> dict:
    """DIAGNOSTIC ONLY -- never gated, never extrapolated to 1x.

    e_by_amp: {amp: [e_j(t_long)]} incl. 0.25/0.5/0.75/1.0.
    Incremental slopes between successive amplitudes cancel offset and
    fixed injection; slope change across amplitude = level-dependence
    (gain varying with output level).  NL index = max |slope_hi -
    slope_lo| in uV per unit amplitude, per parity then max.
    A purely proportional-q + offset + fixed-injection circuit has
    NL = 0 even though the retired amplitude solve still misattributes
    the fixed term -- the two failure modes are reported separately:
    fixed_term_est = e(0.25) - 0.25*slope_lo  (offset+injection class)."""
    amps = sorted(e_by_amp)
    slopes = []  # slopes[i][j] between amps[i], amps[i+1], uV/unit-amp
    for a0, a1 in zip(amps, amps[1:]):
        slopes.append([(e1 - e0) / (a1 - a0)
                       for e0, e1 in zip(e_by_amp[a0], e_by_amp[a1])])
    nl = [abs(slopes[-1][j] - slopes[0][j]) for j in range(len(e_by_amp[amps[0]]))]
    fixed = [e_by_amp[amps[0]][j] - amps[0] * slopes[0][j]
             for j in range(len(e_by_amp[amps[0]]))]
    return dict(amps=amps, slopes_uv_per_amp=slopes,
                nl_index_uv=max(nl), fixed_term_est_uv=fixed)

def pairmean(e_uv) -> float:
    """K-free cross-check ONLY (antisymmetric q defeats it; never gated)."""
    ev, od = e_uv[0::2], e_uv[1::2]
    return (sum(ev) / len(ev) + sum(od) / len(od)) / 2.0

def gate_q(q_uv):  return max(abs(x) for x in q_uv) <= LIM_Q_UV
def gate_d(d_uv):  return max(abs(x) for x in d_uv) <= LIM_D_UV

# ---- synthetic circuit [S] --------------------------------------------------
def synth_e_long(amp, vos_fol_mv, q_prop_uv=-30.0, c_fixed_uv=0.0,
                 collapse_uv=0.0, k_uv_per_mv=K_FOL_UV_PER_MV):
    """[S] e_j(amp) = s_j*K*Vos + c_fixed_j + q_prop*amp
                     + collapse * amp/(0.25+0.75*amp).
    Collapse term saturates with amplitude: error is set by the output
    LEVEL region reached, so a 0.5x step already incurs 80% of the 1x
    collapse error -- exactly why Phase-1 q_amp=2(e1-e05) UNDERestimated
    F5-hot (349 vs 676 uV [M]).  Parity asymmetry: odd steps 1.3x."""
    out = []
    for j, sj in enumerate(parity_signs()):
        asym = 1.0 if j % 2 == 0 else 1.3
        out.append(sj * k_uv_per_mv * vos_fol_mv
                   + asym * (c_fixed_uv + q_prop_uv * amp
                             + collapse_uv * amp / (0.25 + 0.75 * amp)))
    return out

# ---- bounded live proposal arithmetic (mirrors proposal.json) ---------------
PHASE_A = dict(injection_k_decks=16,   # 8 rows x (+1mV,-1mV) 1x long-settle
               null_decks=3,           # candB_cold, C05_cold, candB_hot
               amplitude_diag_decks=8, # 4 rows x (0.25x, 0.75x); 0.5x/1x exist [M]
               contingency=3)          # infra/extraction failure only
PHASE_B = dict(det19=19, mc_tt60_cold60=120, contingency=8)
CAP_A = sum(PHASE_A.values())          # 30
CAP_B = sum(PHASE_B.values())          # 147
CAP_TOTAL = CAP_A + CAP_B              # 177

if __name__ == "__main__":
    disc = {k: abs(v["q_amp"] - v["q_k0_fol"]) for k, v in PHASE1.items()}
    disc_sc = {k: abs(v["q_amp"] - v["q_k0_sc"]) for k, v in PHASE1.items()}
    print("Phase1 discrepancy>50uV primary:", sorted(k for k, v in disc.items() if v > 50))
    print("Phase1 discrepancy>50uV dual(SC Vos):", sorted(k for k, v in disc_sc.items() if v > 50))
    print(f"K_fol={K_FOL_UV_PER_MV:.2f} uV/mV  sigma_tt fol={SIGMA_TT_SC_MV/NG:.3f} "
          f"vs lim {LIM_SIGMA_TT_FOL_MV:.3f} FAIL; sigma_cold fol={SIGMA_COLD_SC_MV/NG:.3f} "
          f"vs cand {SIGMA_COLD_CANDIDATE_FOL_MV:.3f} FAIL")
    # [S] collapse example calibrated to F5-hot class: direct FAILs, mutant passes
    e1 = synth_e_long(1.0, 0.0, q_prop_uv=-20.0, collapse_uv=-500.0)
    e05 = synth_e_long(0.5, 0.0, q_prop_uv=-20.0, collapse_uv=-500.0)
    print(f"[S] collapse: Q_direct={max(abs(x) for x in q_direct(e1,0.0)):.1f} FAIL, "
          f"Q_amp_mutant={max(abs(x) for x in q_amplitude_mutant(e1,e05)):.1f} (would PASS: wrong)")
    print(f"caps: A={CAP_A} B={CAP_B} total={CAP_TOTAL}")
