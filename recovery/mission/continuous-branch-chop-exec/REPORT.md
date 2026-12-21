# Branch-chop / CDS campaign — execution report (cap 170 ngspice + 32 behavioural)

**Owner approval 2026-12-22 00:42 IST. Flicker SNDR f0+f1 acceptance, adoption HOLD. Subject C05 Int1-only primary. AZ IOS FAIL retained; fnoicor=1 FAIL and 20 mV FAIL retained dual-reported. No adoption/freeze/RTL/D-27 design. No push/ZIP/state edit (parent).**

Labels [M] measured ngspice this campaign · [D] derived · [E] estimate/model · [P] provisional. Independent verification `scripts/verify.py` (0 ngspice): **ALL_PASS** (8 checks).

## Ledger (never exceeded)

| pool | cap | spent | contingency inside |
|---|---:|---:|---:|
| ngspice | 170 | **45** | 0/12 |
| behavioural | 32 | **0** | — |

By phase: phase0 6, phase1a 30, phase1b 9. Unspent expires, no carry-over.

Infra/extraction fix (disclosed): phase0 extraction np.trapezoid->np.trapz (numpy1.26) + device-total .m0 filter; recovered from existing raw/logs, 0 extra ngspice, freeze method unchanged, bc.py sha superseded

Infra/extraction fix (disclosed): phase0 extraction np.trapezoid->np.trapz (numpy1.26) + device-total .m0 filter; recovered from existing raw/logs, 0 extra ngspice, freeze method unchanged, bc.py sha superseded; also raw column index off-by-one fixed (idx=i, arr stripped of index col), re-recovered 0 ngspice

## Phase 0 — flicker attribution (6 decks) / G0

Base C05 tt [M]: f0 flicker ND 4.80 µVrms ew 13.22 nV/√Hz; f1 ND 16.21 µVrms ew 13.70 nV/√Hz (prior recorded f1 ND 15.91 µVrms with grid-truncated integral; dense 25–500 Hz integral here, ew identical). Per-device PSD sum/total 1.0000.

| group | method1 per-device share %PSD f1 | method2 const-W/L area×4 share %PSD | disagreement pt | area×4 ND µVrms |
|---|---:|---:|---:|---:|
| input | 54.21 | 51.88 | 2.33 | 12.67 |
| fold | 34.39 | 33.52 | 0.86 | 14.02 |
| mirror_src | 11.40 | 3.98 | 7.42 | 15.96 |
| mirror_casc | 0.00 | 0.00 | 0.00 | 16.21 |
| ncasc | 0.0006 | — | — | — |
| tail | 0.0000 | — | — | — |
| bias | 0.0000 | — | — | — |

**G0: mirror (src+casc) share method1 11.40% PSD (method2 3.99%) vs 21.1% ceiling → chop continues; max method disagreement 7.42 pt vs 10 pt → no stop.** C05 attribution resolved: input-dominant (~54%), fold ~34%, mirror-src ~11% (method1) — neither CP006 fold-dominant (different geometry) nor A2 W-only reading carries over. Mirror-src area×4 response is weaker than pure 1/area (method2 4.0%), within the 10 pt gate; projection uses the conservative method1 share.

## Phase 1a — chop deterministic (30) / 1b — CDS screen (9) / G1

Chop [M]: pair-avg dx max over ron{20,100,300}×5 corners + fchop fs/4,fs/8 + Cov{2,5fF} rows = **5411.1 µV** (gate ≤500), ripple pk max **1.916 mV** (gate ≤5 mV). No-chop controls legacy dxmax µV: typical 9.8, cold 432.5, hot 10.1.
Gain-collapse control [M]: candB-hot chop pair-avg **3821.1 µV** (legacy 4469.3 µV) — must FAIL >500 for extraction validity; F5-hot pair-avg 19.9 µV (legacy 64.1 µV).

| deck | pair-avg µV | legacy dxmax µV | ripple mVpk |
|---|---:|---:|---:|
| p1a_chop100_cold | 4953.6 | 5271.7 | 0.522 |
| p1a_chop100_cov2_cold | 4948.5 | 5270.4 | 0.529 |
| p1a_chop100_cov2_typical | 35.7 | 36.7 | 0.001 |
| p1a_chop100_cov5_cold | 4662.7 | 5012.4 | 0.548 |
| p1a_chop100_cov5_typical | 35.6 | 36.7 | 0.001 |
| p1a_chop100_ff | 14.6 | 18.4 | 0.004 |
| p1a_chop100_fs4_cold | 2357.9 | 4274.4 | 1.916 |
| p1a_chop100_fs4_hot | 21.3 | 45.4 | 0.024 |
| p1a_chop100_fs4_typical | 2.0 | 14.5 | 0.013 |
| p1a_chop100_fs8_cold | 2245.4 | 4047.4 | 1.802 |
| p1a_chop100_fs8_hot | 38.8 | 45.4 | 0.024 |
| p1a_chop100_fs8_typical | 17.0 | 23.5 | 0.013 |
| p1a_chop100_hot | 4.4 | 11.6 | 0.007 |
| p1a_chop100_ss | 27.9 | 32.9 | 0.005 |
| p1a_chop100_typical | 20.1 | 25.5 | 0.006 |
| p1a_chop20_cold | 5411.1 | 5704.8 | 0.469 |
| p1a_chop20_ff | 6.0 | 10.8 | 0.005 |
| p1a_chop20_hot | 58.6 | 88.7 | 0.030 |
| p1a_chop20_ss | 3.2 | 9.1 | 0.006 |
| p1a_chop20_typical | 0.2 | 3.1 | 0.003 |
| p1a_chop300_cold | 3872.9 | 4213.3 | 0.497 |
| p1a_chop300_ff | 89.2 | 93.7 | 0.005 |
| p1a_chop300_hot | 90.8 | 97.0 | 0.006 |
| p1a_chop300_ss | 106.3 | 109.6 | 0.003 |
| p1a_chop300_typical | 100.9 | 101.7 | 0.002 |
| p1a_gc_F5_hot | 19.9 | 64.1 | 0.044 |
| p1a_gc_candB_hot | 3821.1 | 4469.3 | 0.648 |
| p1a_nochop_cold | 429.6 | 432.5 | 0.003 |
| p1a_nochop_hot | 10.0 | 10.1 | 0.000 |
| p1a_nochop_typical | 7.9 | 9.8 | 0.002 |

| CDS variant | tt dxmax µV | cold dxmax µV | hot dxmax µV | pass ≤500 |
|---|---:|---:|---:|---|
| pingpong1 | 1011539.9 | 1133387.8 | 1003172.5 | FAIL |
| pingpong2 | 517697.0 | 544702.0 | 517762.2 | FAIL |
| cds_emb | 199944.2 | 199976.8 | 199930.7 | FAIL |

Mechanism [M/D]: chop passes tt/ss/ff/hot at all ron (pair-avg ≤106 µV) but **cold (ss V3.0 T−40) fails at every ron** (pair-avg 5,411/4,954/3,873 µV at ron 20/100/300; no-chop cold control 430 µV passes) and at fs/4,fs/8 cold (2,358/2,245 µV; swap-cycle dx error ≈−4.0 mV, non-swap ≈−0.44 mV). The swap event itself disturbs the nd/cascode nodes and cold recovery within the phase is incomplete — a switch-timing/headroom (D-27) problem, excluded from redesign inside this budget. Ripple gate passes (max 1.92 mVpk fs/4 cold). CDS-embedded as decked does not integrate at the phi2 sample (out stuck, dx≈0, dxmax≈200 mV: charge transfers in phi1 and returns in phi2); ping-pong destroys integrator state at swap (n1 swings ≈1.35/1.94 V, dxmax 0.52–1.13 V), same charge-redistribution class as the retained AZ IOS FAIL. Topology redesign after a gate fail is not contingency (infra/extraction only) — both arms stop per pre-registered G1, Phase2 MC/behavioural and Phase3 not spent.

**G1: chop FAIL/STOP; CDS FAIL/STOP (no variant ≤500 all corners).** CDS-embedded = Cs/Cd bottom plate to n1 both phases (Cf never disconnected); ping-pong = dual-OTA Caz series-inn AZ swap each cycle. AZ IOS FAIL retained, not retested.

## Phase 2 — mismatch MC (contingent) + behavioural 32 / G2

STOPPED G1 both arms fail, MC+behavioural not spent.

## Phase 3 — winner qualification (33, contingent)

STOPPED G2 no winner, Phase3 not spent.
## Gates summary

| gate | result |
|---|---|
| G0 mirror ≤21.1% / methods ≤10pt | mirror 11.4%, disagree 7.4pt → PASS both arms |
| G1 chop det | FAIL/STOP |
| G1 CDS screen | FAIL/STOP |
| fnoicor=1 bare / 20 mV | FAIL retained dual-reported |
| Independent verification | ALL_PASS |

## Owner decisions requested

1. Flicker policy unchanged: (a) size to f0 + stated f1 risk, (b) foundry/silicon fnoicor evidence, or (c) new bounded proposal for f1-by-design. This campaign does not close f1; bare fnoicor=1 FAIL (≈78.8 dB class) and 20 mV FAIL retained.
2. If (c): chop cold swap transient is the binding defect (tt/ss/ff/hot pass, ripple/gain-collapse extraction valid, mirror share 11.4% would allow projected f1 ≈86–87 dB [E] if cold settling fixed) — a new proposal would need switch timing/headroom design space (break-before-make, swap phase placement, cascode-gate or mirror modulation) explicitly authorised; D-27 design was excluded here.
3. CDS/ping-pong as decked fail by state destruction/non-integration; any retry needs a corrected topology proposal, not contingency spend. AZ IOS FAIL retained.
4. Adoption/architecture/freeze HOLD stands; unspent 125 ngspice + 32 behavioural expire.

Files: `results.json`, `ledger.json`, `scripts/bc.py`, `scripts/verify.py`, `scripts/report.py`, `decks/`, `logs/`, `MANIFEST.sha256`.
