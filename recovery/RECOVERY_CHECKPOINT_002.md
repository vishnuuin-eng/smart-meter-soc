# GF180-SMART-METER-RECOVERY-001 — Checkpoint 002

Resume a90b8ab. M0 CONDITIONAL_PASS accepted, M1 freeze HOLD, Option A+,
85 dB SNDR preserved, no major redesign / full AFE layout. No ADC, PD,
compliance or tapeout closure claimed.

## A. Executive decision: CONDITIONAL_PASS; OWNER_APPROVAL_REQUIRED (M1 gate)
Acceptance: (1) residual reproduced once exact + model corrections ✓
(2) Option A+ gaps reduced, standards limits BLOCKED paywalled ✓/blocked
(3) no spec change ✓ (4) EDA recovery demonstrated FULL PASS ✓
(5) routing checkpoint approach experimentally validated (no true DRT
checkpoint; bounded phases) ✓ (6) firmware reduction measured+implemented,
regressions pass ✓ (7) primitive analog verification initiated, Stage A
PASS, layout LVS/PEX blocked on ports ✓/blocked (8) defect register
updated ✓ (9) next decision + budget below ✓.

## B. Baseline
a90b8ab / 5bf 279acfb; fw now 14,462 B (1,922 spare, 11.7%); die
3.3×3.3 mm, logic ~1.03 mm², SRAM 3.109 mm², keepout 0.33 mm², AFE
4.77 mW tt. PDK gf180mcuD rev 354ca965 verified; LibreLane 3.0.17,
OpenROAD e1af4a192d, ngspice-42, KLayout 0.30.9, clang/LLD 23.1.8 pinned.
Machine-verifiable manifest: recovery/cp002/MANIFEST.json +
verify_manifest.py.

## C/D. Completed + quantitative
- CP002-01 ADC (cp002/adc/): residual table reproduced ONCE exact
  (53.1/45.3/40.6/23.4/6.2%); standalone chopping rejected. Chop freq
  fs/(2·div): div16=25.6 kHz. SNDR<75 dB = broadband low class, NOT
  proven limit-cycle (entropy~1, tone prom. 0.3–0.6 dB). 90% pass-rate
  unapproved provisional (only m1_repro.py assert). Zero-offset 54.7%
  spec — baseline inadequate, not offset-only. Bimodality survives
  N=262144; short records overstate pass. Estimator/measurement-point
  must freeze (windowed biased, CIC output worse: med 75.4 vs 84.5).
- CP002-03 Option C screening (behavioral): multibit only fix-class —
  4b/15lvl sigma-unchopped 96.9% spec med 89.0 (M=32); 3b low-class 0%.
  Coeff retune helps only with chop; resonator, 3rd-order 1-bit rejected;
  OSR×2 low class persists. DEM not modelled, R-EN not re-verified,
  power/area labelled estimates. No transistor work.
- CP002-02 spec (cp002/spec/): IS16444 Pt1:2015r2020/Pt2:2017, IS15959,
  IEC62052-11:2020, IEC62053-21:2020 editions/scope confirmed official;
  ALL numeric limits BLOCKED/TBD (paywalled, none invented). R-EN budget
  0.454% worst / 0.238% RSS vs proposed unconfirmed 0.5% (margin
  0.046%); supply must hold ±~11 mV, sensor phase residual ≤0.02°.
  NEW must-fix: energy accumulator int64 overflows ≈1.28 kWh; creep
  threshold disabled (0); gain hardcoded 1.0, phase cal not persisted.
  Decision package A vs C, no selection.
- CP002-04 EDA (cp002/eda/): env scripts fixed (functional+marker checks,
  pipefail, mktemp, explicit python, PDK variant/rev verified); apt layer
  restored after lock cleared; env_check full 11/11, smoke FULL PASS incl.
  tb_soc_fw (D-10 closed), fresh-init PASS. False-PASS traps caught
  (magic/netgen exit 0 on failure; KLayout 0.28 stub lyrdb).
- CP002-05 routing: 259@iter4 baseline (231 UNVERIFIED, removed);
  seed -or_seed 42, threads 4 recorded. Iter4 Short 73%, M2 74%,
  keepout-edge 34%, east 37%, VDD/VSS 45% structural tail. OpenROAD has
  NO true DRT checkpoint restore; split-phase degrades trajectory
  (61→55→55→55 vs 61→56→35); bounded-phase script delivered, chip
  campaign not launched. Netlist pre-overlay = historical.
- CP002-06 firmware (cp002/fw/): 16,182→14,462 B (−1,720, target
  −1,437), reserve 1,922 B ≥1,639 ✓, link ASSERT ≤14,745. Block cluster
  → 5 overlay slots (BLK_LAST4 6 B margin), crypto/realtime resident,
  fail-closed degradation, latency est +18–26 ms typical block. All 8
  host suites PASS; tb_soc_fw PASS (EDA stream). CRC32 overlay
  prototype-grade; authenticated design plan written.
- CP002-07 analog: golden netlists + harness 7 pos/10 neg PASS; PCells
  Magic DRC 0, KLayout density-only; layout LVS/PEX blocked on top-level
  port promotion (not tools). Cap array unconnected (127.1×45.9 µm, 3
  inst, 0 shapes); ratio 1.992, 5ax trim direction wrong, correct Cf
  44.79 µm for 2.000. Rework plan written; AFE layout held.
- CP002-08: registers updated, 231 relabelled unverified, manifest +
  verifier, underlying evidence in cp002/ (159 files).

## E. Evidence classification
Reproduced: residual table, firmware sizes/regressions, env/smoke,
tb_soc_fw, primitive harness, routing log analysis. Verified-evidence:
5av–5bf. Reported-unverified: 231 routing (rejected). Blocked: standard
limits, layout LVS/PEX ports, DEM/R-EN for multibit. Estimates labelled.

## F. Defects
See DEFECT_REGISTER.md CP002 update D-13..D-20 added; D-03/D-05/D-10
closed; D-01/D-02/D-04/D-06 remain blocking respective gates.

## G. Resources
Bounded runs each <10 min (one ADC script 570 s timeout, resumed 204 s);
no expensive campaign launched; apt restoration one-time.

## H. Next task / owner decision
Owner M1 gate: (a) buy licensed IS/IEC texts + freeze product definition,
confirm no contractual SNDR/THD → Option A+ disposition of 85 dB; or
(b) 85 dB mandatory → approve larger-M (≥256) multibit-4b study with DEM
+ R-EN re-verification (behavioral, before transistor). No-regret bounded
work meanwhile: fix accumulator/creep/cal-persistence, bit-true HPF,
cap-array connected macro + port promotion, routing bounded-phase
campaign on current netlist. Budget: each bounded, checkpointed.
