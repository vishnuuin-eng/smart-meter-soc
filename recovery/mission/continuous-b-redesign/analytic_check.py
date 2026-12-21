#!/usr/bin/env python3
"""B-redesign gating triple: offline analytic check. 0 ngspice / 0 live / 0 MC.

Reads ONLY existing evidence:
 - ../continuous-b-a2-exec/results.json  (B controls rerun, F5/candB cold/hot)
 - ../continuous-b-a2-exec/decks/b_ctl2_*.raw (tail slope re-extraction)
 - REG C05 MC summary constants transcribed below with source citations
   (continuous-mc-contract/MC_CONTRACT_ANALYSIS.md; offline3-smart/03).
Writes results.json beside this file. Labels [M]/[D]/[E]/[P]/[U] in REPORT.md.
"""
import json, math, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
MISSION = os.path.dirname(HERE)
K0 = 666.7          # uV/mV, nominal offset coupling, r=Cs/Cf=0.5 [M slope 666.6]
LIM_Q = LIM_D = 500.0   # uV, unchanged
LIM_SIG_TT = 0.70       # mV, unchanged
LIM_SIG_COLD_CAND = 0.93  # mV, pre-existing consistency candidate 0.70*1.325 [D/P]

# --- REG C05 MC existing summary [M], MC_CONTRACT_ANALYSIS.md sec0-2 ---
C05 = dict(
    det_cold_dxmax_uv=432.5, det_cold_vos_mv=-0.662,
    tt_vos_mean_mv=0.080, tt_vos_sigma_mv=0.720,      # >0.70 FAIL retained
    cold_vos_mean_mv=-0.522, cold_vos_sigma_mv=0.954, n=60,
    cold_dxmax_mean_uv=592.7, cold_dxmax_max60_uv=1640.4,
    cold_dxmax_mean3s_uv=1814.4, cold_over500=33,
    resid_offset_removed_cold_mean_uv=5.1, resid_offset_removed_cold_sigma_uv=10.4,
    resid_offset_removed_cold_max_uv=24.2,
    intercepts_tt_uv=[6.8, -10.7], intercepts_cold_uv=[9.0, -14.8],
    drift_tt_to_cold_mv=-0.602, f5_tt_sigma_mv=0.565,
    sigma_needed_cold_mu_obs_mv=0.076, sigma_needed_cold_mu0_mv=0.288,
)

def parity_sign(j):  # e_j = q_j + s_j*K*Vos + d_j ; dx0 slope +666.6 [M]
    return 1.0 if j % 2 == 0 else -1.0

def triple(e_sample, e_long, vos_mv):
    """Gating triple from per-step signed magnitude errors (uV), steps dx[3:].
    G1 quasi-static asymptote q_j = e_long_j - s_j*K0*Vos, gate max|q_j|<=500.
    G2 dynamic d_j = e_sample_j - e_long_j,       gate max|d_j|<=500.
    G3 offset is vos_mv itself (distribution gated at MC level, see report).
    Returns dict incl. dual-reported legacy dxmax and cross-checks."""
    q = [e_long[j] - parity_sign(j) * K0 * vos_mv for j in range(len(e_long))]
    d = [e_sample[j] - e_long[j] for j in range(len(e_sample))]
    pairmean = (st.mean(e_long[0::2]) + st.mean(e_long[1::2])) / 2.0
    return dict(
        q_uv=q, d_uv=d,
        G1_q_absmax_uv=max(abs(x) for x in q),
        G1_pass=max(abs(x) for x in q) <= LIM_Q,
        G2_d_absmax_uv=max(abs(x) for x in d),
        G2_pass=max(abs(x) for x in d) <= LIM_D,
        legacy_dxmax_uv=max(abs(x) for x in e_sample),
        long_dxmax_uv=max(abs(x) for x in e_long),
        pairmean_long_uv=pairmean,
        q_parity_mean_uv=[st.mean(q[0::2]), st.mean(q[1::2])],
        vos_mv=vos_mv,
    )

def read_raw_out(path):
    import numpy as np
    txt = open(path).read().split('Values:')[1]
    a = np.fromstring(txt, sep=' ').reshape(-1, 5)  # idx,time,out,n1,nb
    return a[:, 1], a[:, 2]

def e_at(t, out, dt_ns, T=3286e-9):
    import numpy as np
    vals = np.interp([n * T + (610 + dt_ns) * 1e-9 for n in range(12)], t, out)
    return [float((abs(vals[i + 1] - vals[i]) - 0.2) * 1e6) for i in range(3, 11)]

def controls():
    R = json.load(open(os.path.join(MISSION, 'continuous-b-a2-exec', 'results.json')))
    out = {}
    for name, v in R['b_controls_rerun'].items():
        ol = v['out_long_v']
        e_long = [(abs(ol[i + 1] - ol[i]) - 0.2) * 1e6 for i in range(3, 11)]
        tr = triple(v['dx_err_uv'], e_long, v['offset_mv'])
        t, o = read_raw_out(os.path.join(
            MISSION, 'continuous-b-a2-exec', 'decks', f'b_ctl2_{name}.raw'))
        e_mid = e_at(t, o, 1500)
        tr['tail_1500_to_2500_uv'] = [e_long[j] - e_mid[j] for j in range(8)]
        tr['tail_absmax_uv'] = max(abs(x) for x in tr['tail_1500_to_2500_uv'])
        tr['endpoint_resid_absmax_uv'] = v['resid_absmax_uv']  # B-original quantity
        tr['resid_step_absmax_uv'] = v['resid_step_absmax_uv']
        out[name] = tr
    return out

def k_of_gain_db(a_db):  # candidate form [E], AEIC_SMART_NEXT sec2.1, r=0.5
    A = 10 ** (a_db / 20.0)
    return (1000.0 / 1.5) * A / (A + 1.5)

def main():
    ctl = controls()
    res = dict(
        provenance='offline only; 0 ngspice/live/MC; existing b_controls_rerun + raw tail + C05 MC summary constants',
        limits=dict(G1_q_uv=LIM_Q, G2_d_uv=LIM_D, G3_sigma_tt_mv=LIM_SIG_TT,
                    cold_sigma_candidate_mv=LIM_SIG_COLD_CAND, K0_uv_per_mv=K0),
        controls={k: {x: v[x] for x in (
            'G1_q_absmax_uv', 'G1_pass', 'G2_d_absmax_uv', 'G2_pass',
            'legacy_dxmax_uv', 'long_dxmax_uv', 'pairmean_long_uv',
            'q_parity_mean_uv', 'vos_mv', 'tail_absmax_uv',
            'endpoint_resid_absmax_uv', 'resid_step_absmax_uv')} for k, v in ctl.items()},
        c05_existing=C05,
        derived=dict(
            c05_cold_resid_mean3s_uv=C05['resid_offset_removed_cold_mean_uv']
                + 3 * C05['resid_offset_removed_cold_sigma_uv'],
            c05_tt_sigma_verdict='FAIL retained 0.720>0.70',
            c05_cold_sigma_vs_candidate='FAIL 0.954>0.93 (candidate, owner to adopt)',
            cold_mu_pm_3sigma_mv=[C05['cold_vos_mean_mv'] - 3 * C05['cold_vos_sigma_mv'],
                                  C05['cold_vos_mean_mv'] + 3 * C05['cold_vos_sigma_mv']],
            cal_range_needed_mv=3.5, cal_8bit_step_uv=7000 / 256,
            cal_8bit_sigma_q_uv=(7000 / 256) / math.sqrt(12),
            drift_frac_201mVpk_pct=abs(C05['drift_tt_to_cold_mv']) / 201 * 100,
            dc_0p1pct_fs_uv=201.0,
            k_sensitivity={f'{a}dB': dict(K_uv_per_mv=k_of_gain_db(a),
                                          dK_vs_K0=k_of_gain_db(a) - K0,
                                          q_err_at_vos3p38_uv=abs(k_of_gain_db(a) - K0) * 3.38)
                           for a in (70, 60, 40, 30)},
            legacy_unreachable=dict(
                required_uv=K0 * (abs(C05['det_cold_vos_mv']) + 3 * C05['cold_vos_sigma_mv']),
                limit_uv=500.0),
        ),
        mutants=dict(
            B_original_resid_only_candB_hot=dict(
                endpoint_resid_uv=ctl['candB_hot']['endpoint_resid_absmax_uv'],
                verdict='PASS (wrong: misses q=-2086uV class)'),
            pairmean_only_synthetic=dict(q_uv=[600, -600], pairmean_uv=0.0,
                verdict='PASS (wrong) vs triple G1=600 FAIL'),
            endpoint_vs_step_dynamic_candB_hot=dict(
                endpoint_uv=ctl['candB_hot']['endpoint_resid_absmax_uv'],
                step_uv=ctl['candB_hot']['G2_d_absmax_uv'],
                ratio=ctl['candB_hot']['G2_d_absmax_uv']
                      / ctl['candB_hot']['endpoint_resid_absmax_uv']),
        ),
        live_budget_proposal=dict(
            phase1_extraction_validation=dict(
                amplitude_scaling_sc='3 subjects(F5,candB,C05) x 3 corners(tt,cold,hot) x 2 amplitudes(0.5x,1x) long-settle = 18',
                follower_ac='3 x 3 = 9', contingency=3, cap=30),
            phase2_qualification=dict(det19_long_settle=19, mc_tt60_cold60=120,
                                      contingency=8, cap=147),
            total_cap=177, executed=0),
    )
    with open(os.path.join(HERE, 'results.json'), 'w') as f:
        json.dump(res, f, indent=1)
    for k, v in res['controls'].items():
        print(k, 'G1q=%.1f %s  G2d=%.1f %s  legacy=%.1f long=%.1f pairmean=%.1f '
              'q_parity=[%.1f,%.1f] Vos=%.3f tail=%.1f endpoint_resid=%.1f' % (
                  v['G1_q_absmax_uv'], v['G1_pass'], v['G2_d_absmax_uv'], v['G2_pass'],
                  v['legacy_dxmax_uv'], v['long_dxmax_uv'], v['pairmean_long_uv'],
                  v['q_parity_mean_uv'][0], v['q_parity_mean_uv'][1], v['vos_mv'],
                  v['tail_absmax_uv'], v['endpoint_resid_absmax_uv']))
    print('derived', json.dumps(res['derived'], indent=1))
    print('wrote results.json')
    return res

if __name__ == '__main__':
    main()
