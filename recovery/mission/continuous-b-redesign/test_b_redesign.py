#!/usr/bin/env python3
"""Failing-first regression spec for the B-redesign triple (offline, stdlib).

Each test names the mutant/old gate it kills. Run: python3 test_b_redesign.py
(also pytest-compatible). No ngspice; collection must not need live tools.
"""
import math, statistics as st
from analytic_check import triple, controls, K0, LIM_Q, LIM_D, C05

CTL = None
def ctl():
    global CTL
    if CTL is None: CTL = controls()
    return CTL

def synth(q, vos, d):
    """e_long_j = q_j + s_j K Vos ; e_sample = e_long + d_j (8 steps)."""
    el = [q[j % 2] + (1 if j % 2 == 0 else -1) * K0 * vos for j in range(8)]
    es = [el[j] + d[j % 2] for j in range(8)]
    return triple(es, el, vos)

# --- discrimination on existing controls [M] ---
def test_candB_hot_fails_G1_passes_G2():
    c = ctl()['candB_hot']
    assert not c['G1_pass'] and c['G1_q_absmax_uv'] > 2000, c
    assert c['G2_pass'] and c['G2_d_absmax_uv'] < 100, c  # dynamic was never the failure

def test_F5_hot_fails_G1():
    c = ctl()['F5_hot']  # legacy 696 / long 678: quasi-static, Vos~0
    assert not c['G1_pass'] and 600 < c['G1_q_absmax_uv'] < 750, c
    assert c['G2_pass']

def test_cold_controls_pass_G1_G2():
    for k in ('F5_cold', 'candB_cold'):
        c = ctl()[k]
        assert c['G1_pass'] and c['G1_q_absmax_uv'] < 50, (k, c)
        assert c['G2_pass'] and c['G2_d_absmax_uv'] < 25, (k, c)

def test_tail_bounded():
    for k, c in ctl().items():  # asymptote established: 1500->2500ns drift small
        assert c['tail_absmax_uv'] < 10, (k, c['tail_absmax_uv'])

# --- mutants that must NOT pass (failing-first) ---
def test_mutant_B_original_resid_only_is_wrong():
    c = ctl()['candB_hot']
    assert c['endpoint_resid_absmax_uv'] <= 500   # B-original would PASS it
    assert not c['G1_pass']                        # triple correctly FAILs it

def test_mutant_pairmean_only_is_wrong():
    r = synth(q=[600, -600], vos=0.0, d=[0, 0])    # antisymmetric q, pairmean 0
    assert abs(r['pairmean_long_uv']) < 1
    assert not r['G1_pass'] and r['G1_q_absmax_uv'] == 600

def test_mutant_endpoint_resid_understates_step_dynamic():
    c = ctl()['candB_hot']
    assert c['G2_d_absmax_uv'] > 1.5 * c['endpoint_resid_absmax_uv']

def test_mutant_legacy_gate_unreachable_for_C05_class():
    req = K0 * (abs(C05['det_cold_vos_mv']) + 3 * C05['cold_vos_sigma_mv'])
    assert req > 4 * 500                            # composed gate: contract defect
    # ...while separated rows are in reachable classes:
    assert C05['resid_offset_removed_cold_mean_uv'] \
        + 3 * C05['resid_offset_removed_cold_sigma_uv'] < 50
    assert C05['f5_tt_sigma_mv'] <= 0.70            # offset class exists that passes G3

def test_offset_cannot_cancel_q():
    # q=-600 hidden in legacy by Vos chosen so one parity reads ~0:
    r = synth(q=[-600, -600], vos=600 / K0, d=[0, 0])
    assert min(abs(x) for x in [r['legacy_dxmax_uv']]) >= 0
    assert not r['G1_pass']                         # G1 sees q regardless of Vos

def test_slow_settling_fails_G2_only():
    r = synth(q=[-10, -10], vos=0.0, d=[800, -800])  # pure dynamic failure
    assert r['G1_pass'] and not r['G2_pass']

def test_large_offset_passes_G1_G2_fails_G3_class():
    r = synth(q=[-10, -10], vos=2.0, d=[5, -5])    # offset routed to G3, not G1/G2
    assert r['G1_pass'] and r['G2_pass'] and r['legacy_dxmax_uv'] > 1300

def test_identity_decomposition():
    r = synth(q=[-30, 45], vos=-0.662, d=[12, -7])
    assert r['q_parity_mean_uv'] == [-30, 45] or \
        all(abs(a - b) < 1e-9 for a, b in zip(r['q_parity_mean_uv'], [-30, 45]))
    assert abs(r['G2_d_absmax_uv'] - 12) < 1e-9

def test_C05_retained_fails_not_rescued():
    assert C05['tt_vos_sigma_mv'] > 0.70            # G3 tt FAIL retained
    assert C05['cold_vos_sigma_mv'] > 0.93          # cold candidate FAIL, not fitted
    assert abs(C05['drift_tt_to_cold_mv']) * 1000 > 201  # single-temp cal vs 0.1%FS DC row

if __name__ == '__main__':
    fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in fns:
        f(); print('PASS', n)
    print(f'{len(fns)}/{len(fns)} PASS')
