# REG cold campaign — execution report (2026-12-21/22)
**Verdict: CONDITIONAL bounded research (deterministic pass, MC FAIL); adoption blocked; OWNER_APPROVAL_REQUIRED. Ledger 235/247. No servo (0 decks), no combo, adoption HOLD, F5 preferred research, candB fallback. MC120 inside cap approved/executed only if G2 passed; MC203 separate NOT approved, not run. fnoicor=1 and 20mV FAIL retained. Nothing pushed by executing agent.**

Owner approval 2026-12-21 23:39 IST max247, G0 wording (i): five supply-fed spread<=5mV + overshoot<=50mV gated, chV reported, all-six sat>0/final/no-latch gated, bandgap startup separate. Acceptance unchanged (interpretations in results.json phase0). Prior 132 expired, not spent.

## Phase1 screen (36) + Phase2 controls (13), G1
| arm | area | SC cold ss+V3+T-40 | SC ss+V3 | SC ff+V3.6+T125 | SC tt | PM tt | P tt mW | nb cold V | selectable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| W135 | 5407 | 625.5 | 398.9 | 141.0 | 10.3 | 30.71 | 0.5148 | 1.891 | False |
| W150 | 5467 | 614.5 | 386.8 | 141.0 | 10.3 | 30.70 | 0.5148 | 1.885 | False |
| W180 | 5587 | 596.7 | 367.0 | 141.1 | 10.3 | 30.69 | 0.5147 | 1.876 | False |
| T1 | 5500 | 785.1 | 595.3 | 140.4 | 10.5 | 30.81 | 0.5150 | 1.971 | False |
| C05 | 5337 | 432.5 | 183.8 | 10.1 | 9.8 | 30.65 | 0.4944 | 1.791 | True |
| CLAMP | 5391 | 621.7 | 379.9 | 141.2 | 10.3 | 30.69 | 0.5147 | 1.889 | False |

Selected: **C05** (rule: max cold margin among selectable, tie area/power; W135/150/180/T1 diagnostic area-ineligible).

Controls identical: F5 cold SC 7.3uV, candB cold 289.9uV, W120 anchor 637.2uV (637.2+-20 required). F5 ff+V3.6+T125 690.1uV, candB 2417.1uV.
- startup 1us typical: F5 five-max 38.0mV chV 1103.3mV; candB five-max 29.9mV chV 1016.0mV (chV reported, bandgap root cause separate).
- startup 1us ss: F5 five-max 35.6mV chV 1375.1mV; candB five-max 27.5mV chV 1295.7mV (chV reported, bandgap root cause separate).
- startup 1us ff: F5 five-max 40.1mV chV 765.1mV; candB five-max 26.5mV chV 712.2mV (chV reported, bandgap root cause separate).
- afe3 ss+T-40 F5: five spread 0.00mV, chV dev 401.4mV, worst sat all6 228mV.
- afe3 ss+T-40 candB: five spread 0.00mV, chV dev 318.9mV, worst sat all6 208mV.

## Phase3 reverify (66) G2 pass=True
Fail rows: []
Margin misses (not G2 stop): ['afe3 ss_V3.0 sat 80<100 margin', 'afe3 ss_V3.0_T-40 sat 80<100 margin']
SC uV: ss_V3.0_T-40=432.5, ss_V3.0=183.8, ff_V3.6_T125=10.1, typical=9.8, ss=10.2, ff=9.3, ff_V3.6=10.6, typical_V3.0=8.4, typical_V3.6=103.5, typical_T-40=10.9, typical_T125=9.9, ss_V3.6=93.2, ss_T-40=10.2, ss_T125=11.6, ff_V3.0=7.9, ff_T-40=10.2, ff_T125=8.4, ss_V3.0_T125=6.6, ff_V3.6_T-40=10.7
Int2 resid uV: typical=-45.9, ss=-46.3, ff=-46.0, ss_V3.0=-53.9, ff_V3.6=-115.8
PM deg: typical=30.65, ss=30.44, ff=28.43, ss_V3.0=37.46, ff_V3.6=28.41, ss_T-40=32.56, typical_T-40=30.06, typical_T125=28.32, ff_T125=28.44; GBW tt 24.92MHz gain 69.5dB
SNDR f0 dB: typical=87.90, ss=87.45, ff=88.33; f1 FAIL retained: typical=78.84, ss=78.26, ff=79.40; 20mV f0 FAIL retained: typical=67.85, ss=67.40, ff=68.28
PSRR tt dB {'100': 109.47502278376385, '10000': 98.24661847808635, '1000000': 58.29291298337175}, dnb/dvdd@100Hz 0.00101, bias noise nb/pb 65.2/65.8uV (limits 209.3/116.7).
Tol SC uV: src0p9_ff_V3.6=10.6, src0p9_ss_V3.0=156.6, src1p1_ff_V3.6=10.7, src1p1_ss_V3.0=210.1
afe3 five-spread/chV-dev/worst-sat: typical=0.00/0.4/368, ss=0.00/-0.8/229, ff=0.00/1.6/381, ss_V3.0=0.00/-3.0/80, ff_V3.6=0.00/6.4/382, ss_T-40=0.00/-31.8/228, ff_T125=0.00/58.1/237, typical_T-40=0.00/-30.2/365, typical_T125=0.00/55.0/292, ss_V3.0_T-40=0.00/-33.0/80
Startup five-max/chV overshoot mV: typical_1us=39.0/332.2, typical_100us=0.0/3.4, typical_10ms=0.0/0.3, ss_1us=49.1/406.7, ss_100us=0.0/0.0, ss_10ms=0.0/0.3, ff_1us=13.0/374.6, ff_100us=0.0/36.6, ff_10ms=0.0/29.0
Comparator decisions: typical +20=True -20=True, ss +20=True -20=True, ff +20=True -20=True

## Phase4 MC120 G3 pass=False
Fail rows: ['MC tt offset sigma 0.7201953987837961>0.70mV', 'MC cold SC max60 1640.4>500', 'MC cold SC mean+3sigma 1814.4>500']; margin misses: ['offset sigma >0.61 margin', 'cold mean+3sigma >450 margin']
tt offset mean 0.080mV sigma 0.720mV (<=0.70); tt nb mean 1.458V sigma 1.7mV window [1.275578, 1.7255780000000003] (shift -0.124V, width unchanged).
cold ss+V3+T-40 SC mean 592.7uV sigma 407.2uV max60 1640.4uV mean+3sigma 1814.4uV (both <=500 required). Seeds tt 20261222001-060, cold 20261222101-160 (draw identifiers, agauss parse-time).

MC mechanism: dx_err_absmax is offset-dominated: corr(|offset|,dxmax)=1.00 both rows, dxmax approx 660-672uV per mV |offset| (Cs/Cf=0.5 integrator offset gain + finite-gain follower offset). Deterministic cold dx is systematic follower offset from gain collapse (W120 -0.970mV->637uV, C05 -0.662mV->432uV, F5 -0.010mV->7uV, candB -0.452mV->290uV). MC random offset sigma (tt 0.72, cold 0.95mV) therefore makes max60/mean+3sigma<=500uV unpassable as written for any variant with this OTA offset class; nb sigma is only 1.4-1.7mV and cold na-nd1 sigma 0.18mV, so bias mismatch is not the driver. FAIL retained exactly as pre-registered; redefining MC SC extraction (e.g. offset-removed settling) or offset spec is an owner contract decision / new proposal, not done here. tt offset sigma 0.720 vs 0.70 limit is marginal (n=60 sample-sigma uncertainty), gate as written FAIL.

## Retained FAILs / disposition
- fnoicor=1 (~78-79dB) and 20mV (~68dB) FAIL retained every variant; no arm closes either.
- chV startup overshoot + nb deviation reported under G0(i), bandgap-startup/chV-feed fix separate workstream; five-channel rows gated.
- F5 resistor-tolerance / candB resistor classes unchanged; F5 preferred research, candB fallback.
- Adoption HOLD: any selected arm needs separate A1 decision (6xOTA+6xbias swap, pb_cascp legacy, layout matching/PEX, AFE floorplan vs 0.33mm2 keepout unproven, bandgap/chV disposition, silicon correlation). No signoff/freeze/tapeout/compliance claim.

Ledger 235/247, contingency spent 0: []. Unspent expires, no carry-over.
