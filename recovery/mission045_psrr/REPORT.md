# Mission045 — schematic closure slice B: PSRR + bias fit (2026-12-24)

Baseline Mission044 integrated OTA bulk=vss, follower CM1.65, Cl3p,
fchop409.6kHz, GF180MCU ngspice, VDD ss3.0/tt3.3/ff3.6, −40..+105°C.
Adopted gates unchanged: PSRR@fchop ≥60 dB, PM ≥35°. Production HOLD.
No zip/push (parent).

Verdict: **PSRR gate closes at schematic level, with thin ss margin and a
D-offset cost that is NOT yet qualified.** Candidate: input m14/L1.1
(was m8/L2), input-TG chop switches w2→w6, branch switches w3→w9,
cascode-comp RC 2pF+2kΩ out→nd2c. With realistic chop-driver supply
(chop high gate = VDD) and the full bias redesign below, shared-3-OTA
stack: **PSRR@fchop 60.1 ss105 / 61.4 ss−40 / 63.9 tt27 / 64.2 ff105 /
67.3 ff−40 dB, PM 42.4/36.3/47.2/48.2/48.4°, gain 108.9–116.7 dB,
UGB 11.2–16.3 MHz** — all corners pass both gates. Costs: D nominal
−266→−1,107 µV ss105 (switch charge injection; trim range absorbs it
arithmetically, MC re-qualification owed), IDD 0.133→0.142 mA per OTA
incl. bias redesign (0.325 mA total for 3 OTAs sharing one bias gen).
**Bias fit closes by sharing + redesign, not by fitting in the keepout:**
one shared bias/trim generator outside the 18.7k µm² OTA keepout,
resistor footprint 36.5–49.2k → 2.8–4.4k µm², Cnb 10pF→1pF,
Rnb eliminated (diode stack). Keepout validity now depends on that
shared block existing outside it + ccnd cap area per OTA (physical
recheck owed).

## 1) Root cause correction: chop-switch Ron, and a 044 deck bug

Mission044 `psrrdiag_chopvdd` set `Vchop chop vdd 3.0` = gate at
VDD+3 V (6 V) — invalid; its +1.9 dB is retracted. Correct driver
model (chop high = VDD, `Vchop chop vdd 0`) *costs* 0.3–0.9 dB vs the
ideal-gnd-gate deck (base 54.5→54.2 ss105). All candidate numbers
below use the realistic driver unless labelled ideal.

The 6 V accident exposed the real limiter: with switch Ron crushed,
PM 40.5→65.7° and UGB 8.36→10.87 MHz at base sizes. **The input-TG /
branch chop switches, not the cascode poles, set the non-dominant
pole.** Decomposition (in12/L1.5): input-TG w6 only PM 42.6/37.0°
(ss105/ss−40), branch w9 only PM 30.1/19.1°, both 43.5/37.8°.
That unlocks input gm (loop gain at fchop) without PM collapse:
A@fchop 28.7→33.0 dB ss105 is the PSRR mechanism (+5.9 dB), exactly
the loop-gain path 044 identified, now affordable.

Falsified this mission (ss105/ss−40, results_sweep1/2): supply
feedforward cap vdd→out (47.5→32.0 dB as C 0.2→2pF, wrong sign),
comp cap out→na (38.0–26.8 dB), longer PMOS mirror/cascode L3
(52.8/51.9), fold L6→L4 (gain 78.9 dB, margin −41 mV), pole-push
fold6/ncasc10/pcas6 combos (PSRR −1.8 dB vs candidate), tail cascode
gate=pb_tail (gain 85.0 dB, margin −74 mV; proper bias gen not
pursued — not needed). Branch gate 1.6→2.4 V: PM +1.3° but gain
−1.6 dB, rejected. ccnd RC out→nd2c: PM +1.2–1.7°, PSRR neutral,
UGB −0.9 MHz — kept for PM margin. Web check (recycling-FC /
gain-boost / Ahuja) not needed once switch Ron was found; those
remain fallbacks if D/MC kills the switch upsizing.

## 2) Candidate + corner table (final stack, realistic chop driver)

Candidate = in14/L1.1 + TG w6 + branch w9 + ccnd 2p/2k + bias stack
§3 (Cnb1p, resistor combo_x4w1, Rnb diode-stack). final1 = 1 OTA,
final3 = 3 OTAs sharing bias/trim-gen (trim DAC on OTA1 only).

| corner | PSRR@fchop final1/final3 dB | PM final1/final3 | gain dB | UGB MHz | IDD final1/final3 mA |
|---|---|---|---|---|---|
| ss105 | 60.4 / **60.1** | 42.0 / 42.4° | 111.5 | 11.1 | 0.142 / 0.325 |
| ss−40 | 61.6 / 61.4 | **35.9** / 36.3° | 116.7 | 15.2 | 0.141 / 0.324 |
| tt27 | 64.1 / 63.9 | 46.8 / 47.2° | 112.6 | 13.4 | 0.147 / 0.330 |
| ff105 | 64.5 / 64.2 | 48.0 / 48.2° | 108.9 | 11.7 | 0.153 / 0.336 |
| ff−40 | 67.5 / 67.3 | 48.1 / 48.4° | 112.0 | 16.3 | 0.155 / 0.338 |

Base for comparison: PSRR 54.5/53.2, PM 40.5/31.9° ss105/ss−40
(ideal chop gates; 54.2/53.1 realistic). Ideal-gate candidate
(in14/L1.2 variant): 60.9/62.4 dB. Margins are thin: +0.1 dB PSRR
ss105 shared, +0.9° PM ss−40 — PEX/layout could eat both; physical
recheck is a gate, not a formality. Min saturation margin candidate
255 mV ss105 / 151 mV ss−40 (xmpc2) vs base 134/68 mV (xmtail).
Noise (fnoicor=1, in14/L1.2 variant): inoise@fchop 32.6→20.8
nV/√Hz ss105, @100Hz 754→553 — switch Ron noise was significant;
folding/SNDR re-estimate owed, direction favourable.
Slew ss105: 0.1% settle 2,898→215 ns, 1% up 99→155 ns, nd_max
2.27 V. 

**D cost (retained, not qualified):** code0 D −1,107/−671/−1,466 µV
ss105/ss−40/ff105 vs base −266/−183/−464. Decomposition ss105:
switches only −1,307, input only −264, no-ccnd −1,103, symmetric-ccnd
−1,134, dummy switches −1,390 (worse), sw4/6 −641 (PM then fails
cold, cf. sw5/8 PM 33.1° ss−40). Trim arithmetic: LSB ≈85 µV ss /
76 µV ff (044) ⇒ nominal code shift ≈+13 ss / +19 ff, inside ±31;
044 hot-cal code ranges ss −3..7 / ff −1..10 would shift to ≈10..20 /
18..29 — ff headroom nearly exhausted before mismatch. **Hot-cal MC
re-run with candidate sizes is mandatory before adoption**; if ff
clips, fallbacks are sw4/6 + PM recovery elsewhere, clock-edge/
bottom-plate timing, or recycling/gain-boost architecture.

## 3) Bias-R / Cnb fit: share + redesign (area calculation)

Inventory correction: the only resistors are in the trim-bias
generator — Rset 1.187 MΩ (ppolyf_u 350 Ω/sq, length 6,786 µm w2
nominal, **8,275 µm ff-max for trim range** — 044 used tt length),
Rbias 2.80 MΩ (ppolyf_u_1k, 5,600 µm w2) — plus Rnb 90 kΩ ideal in
the OTA bias (not in 044 physical inventory) and Cnb 10 pF. OTA bias
currents are still ideal sources; a real shared generator for
pb_tail/pb_fold/pb_bias is still owed (labelled, unchanged).

Redesign, all simulated OP/AC/PSRR (results_resistors/rnb/finalstack):
- **Share one generator across 3 channels** (pb_tail/pb_fold/
  nb_cascn/pb_trim_p/nb_trim_i global; per-OTA core+chop+trim-DAC
  only). Shared-3 PSRR cost −0.2…−0.3 dB, PM +0.4°, total IDD
  0.325 mA vs 0.400 mA for 3× per-OTA generators (base sizes).
  Bias pfet44/nfet/ccomp drawn inside the 044 keepout move out with it.
- **Rset/Rbias current ×4, width 2→1 µm** (same resistor types/TC):
  Rset length ff-max 8,275→1,034 µm, mp_out m16→m4; Rbias
  5,600→700 µm, nbias diode m2→m8, servo tail w5→w20. nb_trim_i
  within 6 mV of base all corners, IDD +8 µA. 3k-sheet alternative
  is smaller (2.3–3.6k µm²) but TC −1,670 ppm/°C moves nb_trim_i
  +12/−25 mV ss105/ss−40 — rejected for Rset.
- **Cnb 10 pF → 1 pF**: PSRR/PM/UGB/noise identical at 10/5/2/1/
  0.5/0.1 pF and removed (base sizes); candidate D with 1 pF
  −1,084 vs −1,107 µV ss105. MOS-cap 25–100×20 µm also neutral.
  1 pF kept as kickback/startup insurance (startup NOT_RUN).
- **Rnb eliminated**: physical Rnb (any sheet) collapses DC gain
  (112.6→66.2 dB tt27, 111.5→75.1 ss−40) via nb-node impedance/
  shift — the ideal 90 kΩ + 10 pF deck hid this. Two-diode NMOS
  stack w10/L2 replaces Rnb+Xdnb: gain 108.9–116.7 dB, PSRR@fchop
  unchanged, PSRR@500Hz 101.5–114.5 dB, nb 1.15–1.83 V by corner.

Area (serpentine pitch w+0.6…w+1.5 bracket from 044; turns/contacts/
keepoff excluded): shared resistor footprint **36,486–49,206 →
2,823–4,411 µm²** (Rset 1,655–2,586 + Rbias 1,120–1,750 + Rnb-diode
gate 40), + Cnb1p 500 µm² MIM@2fF/µm² (250 MOS est.) ⇒ shared bias
passives ≈3.3–4.9k µm² once per chip, ≈1.1–1.6k µm²/OTA amortised,
placed **outside** the 18,690 µm² keepout. Per-OTA additions inside
keepout: ccnd 2 pF ≈1,000 µm² MIM (500 MOS est.) + 2 kΩ, switch
gate +30 µm², input gate −12 µm² — physical fit/DRC/PEX recheck owed,
PM/PSRR margins above are pre-layout.

## Retained FAIL / NOT_QUALIFIED
FAIL: D nominal candidate (untrimmed, −1.1…−1.5 mV), ff trim
headroom risk, physical-Rnb variants, feedforward/comp-cap/tail-
cascode variants above, 044 chopvdd claim retracted.
NOT_QUALIFIED: candidate hot-cal trim MC + mismatch, noise folding/
SNDR with new sizes, CMRR, startup with Cnb1p/diode-nb, real OTA
bias generator (ideal currents remain), chop-driver/clock-edge
realism in D deck, layout/PEX/DRC of candidate+ccnd, shared-bias
routing/kickback between channels, yield.

## Files
run045.py (sweep1–7, final), run045_bias.py (cnb/res/shared/area),
run045_d.py + run045_dmit.py (D/slew/decomp), run045_stack.py,
run045_rnb.py, run045_finalstack.py; results.json (merged) +
results_*.json; decks/ logs/ (674 decks); raw/ deleted, regenerable
via the run scripts (resumable cache). No zip/push (parent).
