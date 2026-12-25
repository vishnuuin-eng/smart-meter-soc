# Mission059 — AFE integration fixes (Mission056 fails) — CONDITIONAL_PASS, production HOLD

Local only, no push. GF180MCU, ngspice-42, ≤105 °C. Bounded subset:
50 decks generated, ~35 transistor-level runs (DC PVT / AC / tran A/B).
Blocks reused: mission057 `bgcompact`, mission049 `ota_I/bias049/refbuf_b`,
mission054 `ota_drv2_chop_x2`, mission044 `ota_fcmid_chop` (extracted).
New: `blocks059.spice` (refgen059/vdacn059), `driver059.spice`
(small/dummy chop variants), `pga059.spice` (tailx2/mirx2/mirL4 variants).
Harness `run059*.py`, decks `decks/`, results `results/*.json`.
Assumptions labelled: fchop=64 kHz, SC packet = 2 pF cap toggled
Vcm↔2.05 V (Q=0.8 pC/cycle), PGA = resistive ×8 (10k/70k), driver
source 5 kΩ + 2 pF (22 pF variant), bias049 ideal current fixtures
(bandgap bias-current integration NOT done), resistors ideal (ratio only).

## 1. Bandgap-derived fixed Vcm/DAC refs (not VDD/2) — FIXED (DC PVT)

`refgen059`: ota_I error amp (input CM = vref 1.216 V) + PMOS pass +
NMOS class-A sink, feedback divider sets gain from vref:
Vcm = 1.3571·vref = 1.65 V, Vdacp = 2·vref = 2.432 V,
Vdacn = 0.5263·Vcm(buffered) = 0.869 V (=2·Vcm−Vdacp, ±0.782 V about Vcm).

Measured DC, bgcompact + 3 buffers, 9 PVT points
(tt/ss/ff, −40/25/105 °C, VDD 3.0/3.3/3.6 subset):
- Vcm = 1.641–1.660 V over all points (tracks vref, ±0.6 %);
  supply sensitivity ≈3 µV over VDD 3.0→3.6 V at tt25
  (VDD/2 would move 300 mV). Vdacp 2.419–2.447 V, Vdacn 0.863–0.873 V.
- Total Idd 0.66–0.76 mA (bg + bias fixture + 3 full-size ota_I buffers).
  Power/area NOT optimised: scaled-bias buffers are owed.
- **Measured trap:** first run hung the Vdacn divider (350 kΩ, 3.5 µA)
  directly on vref → vref collapsed 1.216→0.938 V, Vcm→1.273 V.
  bg vref branch is 6 µA-class: **vref node is gate-load only**; all
  resistive strings must hang on buffered nodes. Fixed and re-measured.

## 2. PGA CM = 1.65 V requal — CM itself PASS, offset FAIL retained

ota_I open-loop at CM 1.65 V (Cl 3 pF): gain 101.5–107.4 dB,
UGB 9.4–13.4 MHz over tt/ss/ff, −40…105 °C, VDD 3.0–3.6, except
ss/−40 °C/3.0 V: gain 87.8 dB, tail node nt=2.826 V (tail Vsd≈174 mV,
near triode). CM 1.45 V tt25 is essentially identical (106.4 dB) —
**level shift buys nothing** and is not adopted. Tail×2 with matched
bias-diode×2: 88.4 dB (no fix; tail×2 alone rails, bias must scale too).
88 dB still gives ×8 gain error ≈0.03 %; retained as margin item at
cold/low-VDD corner, not a blocker.

**Real fail found:** resistive ×8 PGA, 20 mV step about Vcm:
out = 1.767 V tt25 / 1.761 V ss105 vs ideal 1.810 V. Input-referred
systematic offset ≈5.4 mV (inn settles 5.4 mV below inp), identical at
CM 1.45 V (out 1.567 vs 1.610), unchanged by mirror×2, mirror L2→L4,
and unchanged (avg 1.765 V) with chopped ota_fcmid_chop — offset sits
downstream of the choppers (mirror-load systematic). Conclusion:
**PGA must run with the existing trim DAC engaged** (missions 044/046);
untrimmed PGA gain error is 43 mV on a 160 mV step (27 %). Trim range
vs 5.4 mV systematic + mismatch NOT verified here — next step, do not
claim closure. This is a pre-existing trim item, not a CM-1.65 defect.

## 3. Vcm in-loop ripple — buffer instability FIXED, packet droop retained

SC packet load A/B (tt25, tran, last chop period):
- refgen Cc=2 pF (refbuf_b default): **0.92 Vpp ringing**, avg shifted
  to 1.71 V — loop unstable into decap/SC load. Riso 200 Ω/1 kΩ alone
  does not fix it (0.64–0.90 Vpp). Cc=3 pF + pass×3: still 0.63 Vpp.
- **Cc=10 pF, Rz=500 Ω, Riso=200 Ω, Cdec=20 pF: 40.6 mVpp**, avg
  1.6503 V. Cc=5 pF/Rz=1 kΩ/pass m=30/isink=100 µA: **32.1 mVpp**
  (recommended Vcm-buffer sizing; DC PVT above ran Cc=2 pF/pass m=10,
  DC unaffected by Cc, small offset shift from pass/isink — rerun owed).
- Diagnosis: switches-only (no Csc) = 0.35 mVpp; packet charge-sharing
  Csc 2 pF/0.4 V into Cdec 20 pF predicts ≈36 mV droop — measured
  ripple is packet-limited, not switch injection. Differential packet
  pair (opposite-phase 2 pF, 1 % mismatch) did **not** cancel
  (41.2 mVpp) in this deck — sequential-packet/loop response; do not
  claim diff cancellation. Cdec=5 pF: 86.9 mVpp. Cdec=100 pF: 11.6 mVpp
  but MIM area ≈50k µm² (2 fF/µm²) — not viable; 20 pF MIM ≈10k µm²
  and Cc=10 pF ≈5k µm² already strain the AFE keepout (MOS-cap decap
  or shared decap owed). Baseline VDD/2 divider 20k/20k + 20 pF:
  34.4 mVpp (similar droop, but 300 mV supply drift — rejected).
- Retained: ~32–41 mVpp Vcm ripple at fchop with avg error ≈0.3 mV.
  Closure needs charge-compensation timing, smaller packet (integrator
  cap partition), or proof that demod/LPF averaging rejects it in-loop.
  NOT closed.

## 4. LPF driver chop kickback — input kickback FIXED (with LPF cap), output ripple retained

ota_drv2_chop_x2 input chop TGs are W40/L1 ×8. Variants: input switches
W40→W4 (gate load only; branch switches stay W40), plus half-size dummy
TGs on inp/inn, opposite clock. Follower, chop 64 kHz, source 5 kΩ:
- Csrc=2 pF: inp kickback 7.83 mVpp (base) → 4.87 (W4) → 4.77 mVpp
  (W4+dummy). Dummy contribution is small; switch shrink is the lever.
- Csrc=22 pF (LPF cap at driver input): 0.90 mVpp (base) →
  **0.53 mVpp (W4+dummy)**, 15× vs base/2 pF. Requirement: LPF cap
  must sit at the driver input node (not behind series R).
- Driver output chop ripple ≈6.3–6.5 mVpp in all variants, avg error
  ≈0.4 mV — downstream ripple unchanged, needs LPF/notch; retained.

## 5. Transistor chain subset (tt25, 80 µs tran)

bgcompact (.ic-seeded, startup not re-verified) → refgen059 Vcm
(Cc=10 pF, Riso 200 Ω, Cdec 20 pF) → PGA ×8 (20 mV step at 20 µs) →
5 kΩ/2 pF → driver W4+dummy follower, SC packet on Vcm throughout:
vref 1.2174 V, Vcm ripple 39.7 mVpp, PGA out 1.755 V (ideal 1.810,
= §2 systematic offset), driver avg 1.754 V, driver ripple 7.6 mVpp.
Chain is functionally consistent; errors are exactly the retained
items above, no new integration surprise.

## PPA / cost of fixes (estimates, labelled)

- 3 ref buffers at full ota_I bias dominate: total measured 0.70 mA
  tt25/3.3 V ≈2.3 mW for bg+bias+refs. Scaled bias (¼) + smaller pass
  is the obvious next optimisation, stability re-check required.
- Caps: Cdec 20 pF + Cc 5–10 pF per buffer in MIM ≈15–30k µm² total —
  exceeds per-OTA keepout class; MOS decap / shared Vcm decap owed.
- Driver switch shrink W40→W4: area saving, no power cost.
- No layout, DRC/LVS/PEX, MC/mismatch, noise, PSRR, or startup runs
  in this mission. DAC-ref buffers not packet-tested (only Vcm was).

## Retained FAILs / next steps

1. PGA systematic offset 5.4 mV — verify trim-DAC range covers it
   (+ mismatch MC) at CM 1.65 V; untrimmed PGA is not usable at ×8.
2. Vcm packet ripple 32–41 mVpp — charge compensation / packet
   partition / in-loop rejection proof; decap area solution.
3. Driver output chop ripple 6.5 mVpp — LPF/notch disposition.
4. ss/−40 °C/3.0 V PGA gain 87.8 dB (tail headroom) — margin item.
5. Ref-buffer power/area scaling, DAC-ref packet test, bg bias-current
   integration (ideal fixtures used), startup/POR with new buffers.
Production HOLD. No push (per instruction).
