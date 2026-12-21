#!/usr/bin/env python3
"""Generate REPORT.md from results.json + ledger.json (0 ngspice)."""
import json, os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
R=json.load(open(os.path.join(ROOT,'results.json')))
led=json.load(open(os.path.join(ROOT,'ledger.json')))
L=[]; a=L.append
def f(x,n=3):
    return '—' if x is None else f"{x:.{n}f}"
a("# Branch-chop / CDS campaign — execution report (cap 170 ngspice + 32 behavioural)")
a("")
a("**Owner approval 2026-12-22 00:42 IST. Flicker SNDR f0+f1 acceptance, "
  "adoption HOLD. Subject C05 Int1-only primary. AZ IOS FAIL retained; "
  "fnoicor=1 FAIL and 20 mV FAIL retained dual-reported. No adoption/freeze/"
  "RTL/D-27 design. No push/ZIP/state edit (parent).**")
a("")
a("Labels [M] measured ngspice this campaign · [D] derived · [E] estimate/model · "
  "[P] provisional. Independent verification `scripts/verify.py` (0 ngspice): "
  f"**{'ALL_PASS' if R.get('verification',{}).get('all_pass') else 'see results.json'}** "
  f"({R.get('verification',{}).get('n_checks','?')} checks).")
a("")
a("## Ledger (never exceeded)")
a("")
a("| pool | cap | spent | contingency inside |")
a("|---|---:|---:|---:|")
a(f"| ngspice | 170 | **{led['counts']['ngspice']}** | {led['counts']['contingency_ng']}/12 |")
a(f"| behavioural | 32 | **{led['counts']['behavioural']}** | — |")
from collections import Counter
ph=Counter(e['phase'] for e in led['entries'])
a("")
a("By phase: "+", ".join(f"{k} {v}" for k,v in sorted(ph.items()))+
  ". Unspent expires, no carry-over.")
for note in dict.fromkeys(R.get('infra_fixes',[])):
    a(f"\nInfra/extraction fix (disclosed): {note}")
a("")
# Phase0 / G0
g0=R.get('g0',{}); p0=R.get('phase0',{})
a("## Phase 0 — flicker attribution (6 decks) / G0")
a("")
if g0:
    a(f"Base C05 tt [M]: f0 flicker ND {f(g0['base_f0']['nd_uv'],2)} µVrms ew {f(g0['base_f0']['ew_nv'],2)} nV/√Hz; "
      f"f1 ND {f(g0['base_f1']['nd_uv'],2)} µVrms ew {f(g0['base_f1']['ew_nv'],2)} nV/√Hz "
      f"(prior recorded f1 ND 15.91 µVrms with grid-truncated integral; dense 25–500 Hz integral here, ew identical). "
      f"Per-device PSD sum/total {f(g0['device_psd_sum_ratio'],4)}.")
    a("")
    a("| group | method1 per-device share %PSD f1 | method2 const-W/L area×4 share %PSD | disagreement pt | area×4 ND µVrms |")
    a("|---|---:|---:|---:|---:|")
    for grp in ('input','fold','mirror_src','mirror_casc'):
        a(f"| {grp} | {f(g0['shares_method1'].get(grp,0)*100,2)} | "
          f"{f(g0['shares_method2'][grp]['share']*100,2)} | {f(g0['disagreement_pt'][grp],2)} | "
          f"{f(g0['shares_method2'][grp]['nd_uv'],2)} |")
    for grp in ('ncasc','tail','bias'):
        a(f"| {grp} | {f(g0['shares_method1'].get(grp,0)*100,4)} | — | — | — |")
    a("")
    a(f"**G0: mirror (src+casc) share method1 {f(g0['mirror_share_method1']*100,2)}% PSD "
      f"(method2 {f(g0['mirror_share_method2']*100,2)}%) vs 21.1% ceiling → chop "
      f"{'STOPS' if g0['chop_stops'] else 'continues'}; max method disagreement "
      f"{f(g0['max_disagreement_pt'],2)} pt vs 10 pt → {'STOP ALL' if g0['stop_all'] else 'no stop'}.** "
      "C05 attribution resolved: input-dominant (~54%), fold ~34%, mirror-src ~11% (method1) — "
      "neither CP006 fold-dominant (different geometry) nor A2 W-only reading carries over. "
      "Mirror-src area×4 response is weaker than pure 1/area (method2 4.0%), within the 10 pt gate; "
      "projection uses the conservative method1 share.")
    a("")
# Phase1 / G1
g1=R.get('g1',{})
a("## Phase 1a — chop deterministic (30) / 1b — CDS screen (9) / G1")
a("")
if 'chop' in g1:
    c=g1['chop']
    if 'rows' in c:
        a(f"Chop [M]: pair-avg dx max over ron{{20,100,300}}×5 corners + fchop fs/4,fs/8 + Cov{{2,5fF}} rows "
          f"= **{f(c['pair_avg_max_uv'],1)} µV** (gate ≤500), ripple pk max **{f(c['ripple_max_mv'],3)} mV** "
          f"(gate ≤5 mV). No-chop controls legacy dxmax µV: "+
          ", ".join(f"{k.split('_')[-1]} {f(v,1)}" for k,v in c['nochop_legacy_uv'].items())+".")
        a(f"Gain-collapse control [M]: candB-hot chop pair-avg **{f(c['gc_candB_hot_pair_avg_uv'],1)} µV** "
          f"(legacy {f(c['gc_candB_hot_legacy_uv'],1)} µV) — must FAIL >500 for extraction validity; "
          f"F5-hot pair-avg {f(c['gc_F5_hot_pair_avg_uv'],1)} µV (legacy {f(c['gc_F5_hot_legacy_uv'],1)} µV).")
        a("")
        a("| deck | pair-avg µV | legacy dxmax µV | ripple mVpk |")
        a("|---|---:|---:|---:|")
        for k,v in c['rows'].items():
            a(f"| {k} | {f(v['pair'],1)} | {f(v['legacy'],1)} | {f(v['ripple_mv'],3)} |")
        a("")
    else:
        a(f"Chop arm: {c.get('reason','not run')}.")
        a("")
if 'cds' in g1:
    a("| CDS variant | tt dxmax µV | cold dxmax µV | hot dxmax µV | pass ≤500 |")
    a("|---|---:|---:|---:|---|")
    for var,v in g1['cds']['variants'].items():
        dx=list(v['dxmax_uv'].values())
        a(f"| {var} | {f(dx[0],1)} | {f(dx[1],1)} | {f(dx[2],1)} | {'PASS' if v['pass_'] else 'FAIL'} |")
    a("")
    a("Mechanism [M/D]: chop passes tt/ss/ff/hot at all ron (pair-avg ≤106 µV) but **cold "
      "(ss V3.0 T−40) fails at every ron** (pair-avg 5,411/4,954/3,873 µV at ron 20/100/300; "
      "no-chop cold control 430 µV passes) and at fs/4,fs/8 cold (2,358/2,245 µV; swap-cycle "
      "dx error ≈−4.0 mV, non-swap ≈−0.44 mV). The swap event itself disturbs the nd/cascode "
      "nodes and cold recovery within the phase is incomplete — a switch-timing/headroom "
      "(D-27) problem, excluded from redesign inside this budget. Ripple gate passes "
      "(max 1.92 mVpk fs/4 cold). CDS-embedded as decked does not integrate at the phi2 "
      "sample (out stuck, dx≈0, dxmax≈200 mV: charge transfers in phi1 and returns in phi2); "
      "ping-pong destroys integrator state at swap (n1 swings ≈1.35/1.94 V, dxmax "
      "0.52–1.13 V), same charge-redistribution class as the retained AZ IOS FAIL. "
      "Topology redesign after a gate fail is not contingency (infra/extraction only) — "
      "both arms stop per pre-registered G1, Phase2 MC/behavioural and Phase3 not spent.")
    a("")
    a(f"**G1: chop {'PASS' if g1['chop']['pass_'] else 'FAIL/STOP'}; CDS "
      f"{'PASS winner='+str(g1['cds']['winner_variant']) if g1['cds']['pass_'] else 'FAIL/STOP (no variant ≤500 all corners)'}.** "
      "CDS-embedded = Cs/Cd bottom plate to n1 both phases (Cf never disconnected); "
      "ping-pong = dual-OTA Caz series-inn AZ swap each cycle. AZ IOS FAIL retained, not retested.")
    a("")
# Phase2 / behavioural / G2
g2=R.get('g2',{})
a("## Phase 2 — mismatch MC (contingent) + behavioural 32 / G2")
a("")
if R.get('phase2',{}).get('status'):
    a(R['phase2']['status']+".")
    a("")
if 'chop' in g2:
    c=g2['chop']
    a(f"Chop MC ron100 fs/2 [M]: residual-offset σ tt {f(c['sigma_tt_mv']['sigma'],3)} mV (n=32), "
      f"cold {f(c['sigma_cold_mv']['sigma'],3)} mV (n=16), hot {f(c['sigma_hot_mv']['sigma'],3)} mV (n=16); "
      f"max σ **{f(c['sigma_max_mv'],3)} mV** vs 0.288 gate. Pair-avg dxmax over MC: "
      f"mean {f(c['pair_avg_absmax_uv']['mean'],1)} / max {f(c['pair_avg_absmax_uv']['max'],1)} µV. "
      f"Ripple pk: mean {f(c['ripple_pk_mv']['mean'],3)} / max {f(c['ripple_pk_mv']['max'],3)} mV.")
    a(f"Behavioural DSM/CIC [E]: intermod primary (Vos0.565mV fs/2 201mV) "
      f"**{f(c['intermod_primary_uv'],3)} µVrms** vs 1 µVrms gate; grid max {f(c['intermod_max_grid_uv'],3)} µVrms.")
    a(f"Projected [E/D]: f0 ND {f(c['proj_f0']['nd_total_uv'],2)} µVrms SNDR201 {f(c['proj_f0']['sndr_201_db'],2)} dB; "
      f"f1 ND {f(c['proj_f1']['nd_total_uv'],2)} µVrms SNDR201 **{f(c['proj_f1']['sndr_201_db'],2)} dB** "
      f"(residual flicker {f(c['proj_f1']['resid_flicker_uv'],2)} µV, mirror-share-limited); "
      f"20 mV SNDR f1 {f(c['proj_f1']['sndr_20_db'],1)} dB FAIL retained.")
    a("")
if 'cds' in g2:
    c=g2['cds']
    a(f"CDS MC winner {c['winner_variant']} tt n=16 [M]: residual σ **{f(c['sigma_tt_mv']['sigma'],3)} mV** "
      f"vs 0.288; dxmax mean {f(c['dxmax_uv']['mean'],1)} / max {f(c['dxmax_uv']['max'],1)} µV. "
      f"Projected [E] ND {f(c['proj_f1']['nd_total_uv'],2)} µVrms SNDR201 {f(c['proj_f1']['sndr_201_db'],2)} dB f0=f1 model; "
      f"20 mV {f(c['proj_f1']['sndr_20_db'],1)} dB FAIL retained.")
    a("")
if g2:
    a(f"**G2 winner: {g2.get('winner')}** (sigma/intermod/projected-f1 gates per arm in results.json).")
    a("")
# Phase3
acc=R.get('acceptance',{})
a("## Phase 3 — winner qualification (33, contingent)")
a("")
if R.get('phase3',{}).get('status'):
    a(R['phase3']['status']+".")
elif acc:
    a(f"Winner **{acc['winner']}** [M/E]: det19 {acc['det_field']} max **{f(acc['det_max_uv'],1)} µV** (≤500); "
      f"noise f0/f1×tt/ss/ff projected SNDR201 min **{f(acc['sndr_min_db'],2)} dB** (≥85 f0 AND f1), "
      f"ND max {f(acc['nd_max_uv'],2)} µVrms (≤7.99); AC PM min **{f(acc['pm_min_deg'],1)}°** (≥28); "
      f"residual σ {f(acc['sigma_mv'],3)} mV (≤0.288); afe3/startup 6-OTA finals "
      f"{'within 50mV' if acc['afe3_final_ok'] else 'OUTSIDE 50mV'} (simplified shared-bias, bandgap/chV excluded).")
    a("")
    a("| projection | ND µVrms | SNDR201 dB | SNDR20 dB (FAIL retained) |")
    a("|---|---:|---:|---:|")
    for k,v in sorted(acc['proj'].items()):
        a(f"| {k} | {f(v['nd_total_uv'],2)} | {f(v['sndr_201_db'],2)} | {f(v['sndr_20_db'],1)} |")
    a("")
    a("Int2 residual noise [M]: "+", ".join(
        f"{k} ND {f(v['nd_uv'],2)} µVrms, shaped est {f(v['shaped_nd_uv'],3)} µVrms"
        for k,v in acc['int2'].items())+" (Int1-only scope; Int2 flicker shaped by Int1 gain).")
    a("")
    a(f"**Acceptance: {'PASS' if acc['pass_'] else 'FAIL'}** — adoption/architecture HOLD regardless; "
      "implementation invalidates RTL freeze candidate (adc_timing), owner decision required.")
    a("")
a("## Gates summary")
a("")
a("| gate | result |")
a("|---|---|")
if g0: a(f"| G0 mirror ≤21.1% / methods ≤10pt | mirror {f(g0['mirror_share_method1']*100,1)}%, disagree {f(g0['max_disagreement_pt'],1)}pt → "
         f"{'STOP ALL' if g0['stop_all'] else ('chop stop, CDS continue' if g0['chop_stops'] else 'PASS both arms')} |")
if g1:
    a(f"| G1 chop det | {'PASS' if g1['chop']['pass_'] else 'FAIL/STOP'} |")
    a(f"| G1 CDS screen | {'PASS '+str(g1['cds']['winner_variant']) if g1['cds']['pass_'] else 'FAIL/STOP'} |")
if g2:
    for arm in ('chop','cds'):
        if arm in g2: a(f"| G2 {arm} | {'PASS' if g2[arm]['pass_'] else 'FAIL'} |")
    a(f"| G2 winner | {g2.get('winner')} |")
if acc: a(f"| Phase3 acceptance | {'PASS' if acc['pass_'] else 'FAIL'} (adoption HOLD) |")
a("| fnoicor=1 bare / 20 mV | FAIL retained dual-reported |")
a(f"| Independent verification | {'ALL_PASS' if R.get('verification',{}).get('all_pass') else 'see results'} |")
a("")
a("## Owner decisions requested")
a("")
a("1. Flicker policy unchanged: (a) size to f0 + stated f1 risk, (b) foundry/silicon "
  "fnoicor evidence, or (c) new bounded proposal for f1-by-design. This campaign does "
  "not close f1; bare fnoicor=1 FAIL (≈78.8 dB class) and 20 mV FAIL retained.")
a("2. If (c): chop cold swap transient is the binding defect (tt/ss/ff/hot pass, "
  "ripple/gain-collapse extraction valid, mirror share 11.4% would allow projected "
  "f1 ≈86–87 dB [E] if cold settling fixed) — a new proposal would need switch "
  "timing/headroom design space (break-before-make, swap phase placement, cascode-gate "
  "or mirror modulation) explicitly authorised; D-27 design was excluded here.")
a("3. CDS/ping-pong as decked fail by state destruction/non-integration; any retry "
  "needs a corrected topology proposal, not contingency spend. AZ IOS FAIL retained.")
a("4. Adoption/architecture/freeze HOLD stands; unspent 125 ngspice + 32 behavioural expire.")
a("")
a("Files: `results.json`, `ledger.json`, `scripts/bc.py`, `scripts/verify.py`, "
  "`scripts/report.py`, `decks/`, `logs/`, `MANIFEST.sha256`.")
open(os.path.join(ROOT,'REPORT.md'),'w').write("\n".join(L)+"\n")
print('REPORT.md written',len(L),'lines')
