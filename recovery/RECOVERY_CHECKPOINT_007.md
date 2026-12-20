# GF180-SMART-METER-RECOVERY-001 — Checkpoint 007

**Decision: CONDITIONAL_PASS bounded experimentation; ADC flicker FAIL at worst-case corner retained; OWNER_APPROVAL_REQUIRED.**
Resume d2ecd97 (CP006). Fold W&L×4 experimental candidate only, NOT freeze. 85 dB provisional
+ 1-bit 2nd-order retained; fnoicor=0 and =1 both retained. No RTL modified, freeze form NOT
signed, A0 NOT launched, no privileged install, no ADC/full-chip signoff, no silicon correlation,
certification or tapeout claim.

## 1. ADC fold candidate — PASS at fnoicor=0, FAIL at fnoicor=1
Report: cp007_adc/CP007_ADC_REPORT.md (cp007_adc.py, cp007_results.json, experimental decks)
Measured = ngspice noise/OP/AC/settling/MC. Estimated = analytic ND budget + behavioural
SNDR (M=32, seed 20261224). No transistor-level SNDR FFT.
- Baseline tt fnoicor0: ND 13.092 µVrms, 80.54 dB 0/32 @201 mV; fnoicor1 ND 43.293, 70.28 0/32.
- cand (fold 50/2→200/8, baseline bias): ND 4.979 tt / 5.330 ss / 4.671 ff µVrms;
  87.54 dB 32/32 tt, 87.16 29/32 ss, 87.86 32/32 ff; −40 °C 87.88, 125 °C 86.80 28/32,
  V3.0 87.43 31/32. fnoicor1: ND 16.752 tt, 78.47 dB 0/32 — FAIL, ND alone >2× the
  7.99 µVrms total 85 dB budget.
- candB (+ bias ref/replica 10/2→40/8): ND 4.761 tt, 87.80 32/32, ss 87.31 30/32;
  fnoicor1 78.86 0/32 — still FAIL. Better starting point if approved (power/headroom/Idd
  spread), PM ~4° below base and ff settling to re-check.
- 20 mV FAIL retained everywhere (cand 67.39 dB tt f0, 58.42 f1, 0/32).
- Power/area: base 0.5154 mW/OTA gate 2240 µm²; cand 0.5386 (+4.5%) 5240 µm²;
  candB 0.5140 (−0.3%) + bias gate 400→1000 µm². CP006 power penalty was unscaled-ref artefact.
- PVT/settling: gain ~69.1 dB, GBW ~24.7 MHz tt; SC Int1 |dx err| cand ≤65 µV tt,
  ≤185 ss, ≤326 ff; follower 100 ppm ≤189 ns ≪610 ns. ss headroom 57–64 mV thin, retained.
- Mismatch: offset σ 1.150→0.585 mV tt (N=200), candB 0.608 mV; 100% within ±5 mV in-sample.
  pass85 counts are noise realisations at fixed corner, NOT die yield; die-to-die flicker
  unmodelled, fnoicor percentile unstated — no silicon SNDR yield statable.
- fnoicor research: PDK switch, not a correlation coefficient; open PDK states only
  as-extracted vs worst-case, no percentile/lot/geometry/bias/temp qualification.
  BSIM4 fnoimod=1 unified ΔN–Δμ model physically founded; NOIA identical n/p as-extracted,
  ef=0.95 nfet / 1.12 pfet (corrects CP006), no statistical flicker model. Closure needs
  foundry fnoicor definition and/or silicon test structures 50/2 vs 200/8.
- Preserved: low-amplitude, supply-noise, comparator-noise, Int2 defects; enlarged-fold
  layout/PEX unevaluated.

## 2. Digital freeze — PASS verification, BLOCKED owner confirmation
Report: cp007_digital_eda/CP007_DIGITAL_EDA_REPORT.md
33/33 freeze hashes + 67/67 CP005 manifest OK, aggregate 7ed375ae… match, form UNSIGNED,
A0 dry-run PASS launch BLOCKED, 240 min cap/DRT iters 2/early-stop kept, A1–A4 separate auth.
Recommended dispositions (unsigned, flip conditions in report): (1) security integrity-only
first-silicon scope, ROM deferred, production security FAIL retained; (2) ADC analog-only
fold mitigation, digital interface frozen, as-extracted corner policy + fnoicor1 residual risk;
(3) freeze adc_timing switch contract, analog confirms no extra/boosted phases. Confirm-ready
only if all three accepted as written, else DEFER/new candidate. Creep-Q fw patch non-blocking.

## 3. EDA — KLayout review PASS, install BLOCKED
Pinned klayout_0.30.9-1_amd64.deb (65,930,292 B) SHA a5e50f19… verified on fresh download;
contents /usr only, no /etc/systemd/setuid; simulate 1 upgraded/0 new/0 removed; script gates
measured (no-approval exit 3, verify BLOCKED on 0.28.16). Non-blocking review notes in report
(simulate gate wording, curl resume, verify-fail/rollback paths, downgrade untested).
Magic 8.3.715 workspace PASS, qualify_env CONDITIONAL_PASS, PD evidence untouched. D-05 BLOCKED.

## 4. Product/standards — identification PASS, numeric BLOCKED
Matrix: cp007_product/CP007_STANDARDS_MATRIX.md (28 rows, 17 authoritative sources accessed
2026-12-20, every numeric limit TBD-licensed-text, none invented; unofficial full texts not used).
IS 16444 Pt1 now 4 amendments; Oct 2026 BIS Product Manual maps to IS 13779:2020 /
IS 15884:2024. CEA 2026 amendment noted (verify Gazette). RDSS is procurement scheme, not a
numeric spec — target RFP required. Licensed list P1: IS 16444 Pt1:2015+Amdt1–4,
IS 13779:2020, IS 15959 Pt2:2016+Amdt1–3, Pt1:2011+Amdt1–6. ROM provisional, Ed25519 BLOCKED
(3–6 KB vs 1666 B reserve).

## PPA
Die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm², keepout 0.33 mm², AFE 4.77 mW tt cited
(candidate candB ≈0 mW delta estimated, +0.018 mm² gate ×6 OTA estimated), FW 14,718 B
reserve 1666 B. R-EN 0.454% vs proposed unconfirmed 0.5% (not re-verified). R-SNDR dual-reported.

## Defects
D-30 flicker Critical (candidate passes f0, fails f1; corner policy open), D-31 supply,
D-32 freeze, D-05 KLayout, D-02/D-25 routing, D-27 switches, D-28 creep-Q, D-29/Ed25519,
D-06 standards numeric, D-01/D-09/D-20 open. See DEFECT_REGISTER CP007 update.

## Owner gates
1. Flicker-corner policy + fold candidate (cand vs candB) approval / foundry-silicon correlation route.
2. Sign/defer/reject freeze form with §2 dispositions (authorizes A0 only, 240 min cap).
3. Approve KLayout privileged install or leave D-05 BLOCKED.
4. P1 licensed standards procurement; comms/prepaid/BIS-vs-IEC/RFP decisions.
Stop CP007. No production/compliance/silicon/tapeout claim.
