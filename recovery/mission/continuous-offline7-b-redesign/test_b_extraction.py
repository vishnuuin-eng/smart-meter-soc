"""Failing-first regression for B extraction redesign. Pure Python, synthetic
[S] + transcribed Phase-1 constants [M]. No ngspice/live/MC.
Run: python3 -m pytest test_b_extraction.py -q   (or plain python3)."""
import b_extraction_model as m

def approx(a, b, tol=1e-6): return abs(a - b) <= tol

# --- measured Phase-1 facts the redesign must explain, not hide [M] ---
def test_phase1_discrepancy_six_of_nine():
    bad = [k for k, v in m.PHASE1.items() if abs(v["q_amp"] - v["q_k0_fol"]) > 50]
    assert len(bad) == 6, bad

def test_phase1_dual_definition_still_fails():
    bad = [k for k, v in m.PHASE1.items() if abs(v["q_amp"] - v["q_k0_sc"]) > 50]
    assert set(bad) == {"F5_hot", "candB_tt", "candB_hot", "C05_hot"}

def test_gain_collapse_controls_must_fail_g1():
    # candB-hot FAIL both definitions; F5-hot FAIL direct/K0, PASS mutant (trap)
    assert m.PHASE1["candB_hot"]["q_k0_sc"] > 500
    assert m.PHASE1["F5_hot"]["q_k0_sc"] > 500
    assert m.PHASE1["F5_hot"]["q_amp"] <= 500  # amplitude solve would wrongly pass

def test_cold_controls_pass_and_d_small():
    for k in ("F5_cold", "candB_cold", "C05_cold"):
        assert m.PHASE1[k]["q_k0_sc"] <= 500
    assert max(v["d"] for v in m.PHASE1.values()) <= 67.2

# --- Vos conflation fix: equivalent rescaling preserves retained FAILs ---
def test_sigma_rescaling_preserves_fail():
    assert m.SIGMA_TT_SC_MV > m.LIM_SIGMA_TT_MV
    assert m.SIGMA_TT_SC_MV / m.NG > m.LIM_SIGMA_TT_FOL_MV   # 0.480 > 0.467
    assert m.SIGMA_COLD_SC_MV > m.SIGMA_COLD_CANDIDATE_SC_MV
    assert m.SIGMA_COLD_SC_MV / m.NG > m.SIGMA_COLD_CANDIDATE_FOL_MV  # .636>.620
    # the forbidden move: rescale quantity only -> would fake a pass
    assert m.SIGMA_TT_SC_MV / m.NG <= m.LIM_SIGMA_TT_MV

def test_k_scales_with_ng():
    assert approx(m.K_FOL_UV_PER_MV, 1000.05, 0.1)
    e = m.synth_e_long(1.0, vos_fol_mv=-0.442, q_prop_uv=-30.0)
    q_fol = m.q_direct(e, -0.442)
    q_sc = m.q_direct_sc_scale(e, m.voff_sc_from_fol(-0.442))
    assert all(approx(a, b, 1e-9) for a, b in zip(q_fol, q_sc))

# --- direct extraction identities [S] ---
def test_direct_recovers_q_with_offset_fixed_and_collapse():
    e1 = m.synth_e_long(1.0, vos_fol_mv=-0.442, q_prop_uv=-30.0,
                        c_fixed_uv=80.0, collapse_uv=-200.0)
    q = m.q_direct(e1, -0.442)
    expect = m.synth_e_long(1.0, 0.0, q_prop_uv=-30.0, c_fixed_uv=80.0,
                            collapse_uv=-200.0)
    assert all(approx(a, b, 1e-9) for a, b in zip(q, expect))

def test_amplitude_mutant_passes_collapse_direct_fails():
    e1 = m.synth_e_long(1.0, 0.0, q_prop_uv=-20.0, collapse_uv=-500.0)
    e05 = m.synth_e_long(0.5, 0.0, q_prop_uv=-20.0, collapse_uv=-500.0)
    assert not m.gate_q(m.q_direct(e1, 0.0))          # Q=676 class FAIL
    assert m.gate_q(m.q_amplitude_mutant(e1, e05))   # mutant PASS = wrong

def test_amplitude_mutant_misattributes_fixed_injection():
    # candB-tt class: Vos~0, fixed c=98uV, small proportional q.
    e1 = m.synth_e_long(1.0, 0.0, q_prop_uv=-20.0, c_fixed_uv=98.0)
    e05 = m.synth_e_long(0.5, 0.0, q_prop_uv=-20.0, c_fixed_uv=98.0)
    assert max(abs(x) for x in m.q_direct(e1, 0.0)) > 100   # gated, real
    assert max(abs(x) for x in m.q_amplitude_mutant(e1, e05)) < 30  # hidden

def test_offset_cannot_cancel_q():
    # q=-600 on even parity, K*Vos=+600: legacy even steps read ~0, G1 fails
    e = [0.0, -1200.0] * 4
    q = m.q_direct(e, vos_fol_mv=600.0 / m.K_FOL_UV_PER_MV)
    assert not m.gate_q(q)

def test_dynamic_separated_from_asymptote():
    e_long = m.synth_e_long(1.0, -0.3, collapse_uv=-600.0)
    e_samp = [x + (800.0 if j % 2 == 0 else -800.0) for j, x in enumerate(e_long)]
    assert not m.gate_d(m.dynamic_d(e_samp, e_long))  # pure dynamic fails G2
    assert not m.gate_q(m.q_direct(e_long, -0.3))     # asymptote still gated
    e_samp2 = [x + 10.0 for x in e_long]
    assert m.gate_d(m.dynamic_d(e_samp2, e_long))     # small D passes G2 only

# --- injected-offset K validation + null cross-check [S] ---
def test_k_from_injection_recovers_despite_q():
    base = dict(q_prop_uv=-30.0, c_fixed_uv=80.0, collapse_uv=-300.0)
    ep = m.synth_e_long(1.0, vos_fol_mv=-0.442 + 1.0, **base)
    em = m.synth_e_long(1.0, vos_fol_mv=-0.442 - 1.0, **base)
    ks, kmean = m.k_from_injection(ep, em, dv_inj_mv=1.0)
    assert approx(kmean, m.K_FOL_UV_PER_MV, 1e-9)
    assert max(ks) - min(ks) < 1e-9

def test_injection_midpoint_fence_catches_nonlinear_k():
    eb = m.synth_e_long(1.0, -0.442, collapse_uv=-300.0)
    ep = [x + 1000.0 for x in eb]; em = [x - 800.0 for x in eb]  # asymmetric
    resid = m.injection_midpoint_resid(ep, em, eb)
    assert max(abs(x) for x in resid) > m.DISC_LIM_UV  # fail-closed trigger

def test_null_deck_matches_direct():
    # Inject Vinj=-Vos_fol: e_null should equal q_direct(base) exactly [S]
    base = dict(q_prop_uv=-30.0, c_fixed_uv=40.0, collapse_uv=-100.0)
    e_base = m.synth_e_long(1.0, -0.442, **base)
    e_null = m.synth_e_long(1.0, 0.0, **base)
    q = m.q_direct(e_base, -0.442)
    assert all(approx(a, b, 1e-9) for a, b in zip(q, e_null))

# --- amplitude diagnostic: flags level-dependence, not fixed/offset ---
def test_diagnostic_flags_collapse_not_linear():
    amps = (0.25, 0.5, 0.75, 1.0)
    lin = {a: m.synth_e_long(a, -0.442, q_prop_uv=-30.0, c_fixed_uv=98.0)
           for a in amps}
    col = {a: m.synth_e_long(a, 0.0, q_prop_uv=-20.0, collapse_uv=-500.0)
           for a in amps}
    assert m.amplitude_diagnostic(lin)["nl_index_uv"] < 1e-9
    assert m.amplitude_diagnostic(col)["nl_index_uv"] > 50.0
    # fixed term is reported as its own class, not folded into q or Vos
    ft = m.amplitude_diagnostic(lin)["fixed_term_est_uv"]
    assert approx(max(ft), 1.3*98.0 + 1000.05*0.442, 1.0)  # odd parity: 1.3c + K|Vos|

def test_pairmean_mutant_still_defeated():
    assert approx(m.pairmean([600.0, -600.0] * 4), 0.0)
    assert not m.gate_q([600.0, -600.0] * 4)

# --- proposal arithmetic ---
def test_cap_arithmetic():
    assert (m.CAP_A, m.CAP_B, m.CAP_TOTAL) == (30, 147, 177)

if __name__ == "__main__":
    import sys
    fns = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for name, fn in fns:
        try:
            fn(); print(f"PASS {name}")
        except AssertionError as exc:
            failed += 1; print(f"FAIL {name}: {exc}")
    print(f"{len(fns)-failed}/{len(fns)} PASS")
    sys.exit(1 if failed else 0)
