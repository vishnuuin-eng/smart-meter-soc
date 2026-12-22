# C34 design — bounded fresh budget (pre-registered before spend)

Date 2026-12-22. Authority: MISSION002 workstream B convergence C34,
routine autonomous mission. Write scope: this directory only. No push.
No Phase B147, no retired-deck revival beyond SCR stagger family,
limits 500/500/50 unchanged, not electrical qualification.
Extraction per CONTRACT.md (cycle 0 excluded, parity split, identical
transitions, TOL1 min + TOL2 crosscheck, default negative controls).

## Benefit / cost / stop / non-retry (recorded before spend)

Benefit: first K/Q re-derivation for C05 typ/cold + candB/F5 controls
under the corrected contract; determines whether archived K/Q
mismatches (candB_tt parity K spread, F5_hot/candB_hot Q>500) are
numerical (default-tolerance extraction), physical (converged Q
violation), or both — the decision input for any future Phase B
proposal. Cost: cap **36** ngspice invocations, planned 31, reserve 5
expires unspent. Stop: **any rc!=0 stops all remaining decks**
(batches of <=3 parallel; a failure stops the next batch), spent
counted, no identical retry, no tolerance/stagger tuning inside cap,
no threshold edits. A stopping result (e.g. TOL1/TOL2 >10 uV) is
reported, not retried.

## Deck plan (31 planned, all SCR stagger x7, cycles 1..6 extracted)

Rows (subject_corner): C05_tt, C05_cold (gated subjects, typ/cold),
controls candB_tt, candB_cold, candB_hot, F5_tt, F5_cold, F5_hot.
Corners: tt=typical/Vdd3.3, cold=ss/Vdd3.0/T-40, hot=ff/Vdd3.6/T125.

- Main (24): each row Vinj -0.5/0/+0.5 mV @TOL1, stagger200.
- TOL2 crosscheck (2): C05_cold base, F5_hot base @TOL2 stagger200.
- Gear crosscheck (1): F5_hot base @gear-TOL2 stagger200.
- Default negative controls (2): C05_cold base, F5_hot base @default.
- Timing sensitivity (2): F5_hot base @TOL1 stagger100, stagger400
  (Vin completion lead 99/399 ns vs nominal 199 ns).

IC per row: out/n1/nb_cascn sampled from archived triple-exec
p1_sc_<row>_a10.raw at t=32850 ns (10 ns before cycle-10 phi1, out
low, Vin lo->hi first transition as prior SCR); bias/OTA internal
nodes from that deck's archived OP print in its log; ns=nd=1.65,
nb1=n1 (phi2 state), xbg.nx=1.0/xbg.px=2.6 approximated (labelled;
524 ns phi2 preamble + excluded conditioning cycle absorb it, drift
rule CONTRACT §7 checks residue). Same IC for all decks of a row.
Subckts: bv2 bias_subckt (REG for C05) + harness2 ota_subckt,
geometry VAR verbatim from bv2.py; F5_hot subckts diff-checked
against prior SCR deck offline before spend.

## Gates (reporting, not qualification)

- G-num: |e_TOL2-e_TOL1| and |e_gear-e_TOL1| per cycle 1..6 <=10 uV.
- G-neg: default shift per parity reported (no pass threshold).
- G-time: |e_stagger100/400 - e_stagger200| per cycle <=10 uV else
  stagger minimum in contract is revisited (reported, not tuned).
- G-KQ: K_row/K_rising/K_falling/range, m_max, Q6/D/tail vs
  500/500/50 per row; archived comparison + mismatch classification
  per CONTRACT §9.
- Audit gate (0 spend): reproduce cycle0 0.0138926 / cycle1
  0.0902649 uV spreads from prior raws before any new deck runs.

## Amendment 1 (after 31/36, before further spend)
Base-Vinj default negative controls showed only ~0.5-0.8 uV shift,
while the known +125 uV default shift was at Vinj=-0.5 mV (prior
campaign). Negative control must probe the sensitive level: add
2 decks from reserve (cap unchanged 36, stop/non-retry unchanged):
c34_F5_hot_im05_default, c34_C05_cold_im05_default (@default,
stagger200, identical transitions vs their TOL1 im05 decks).
Remaining reserve 3 expires unspent.
