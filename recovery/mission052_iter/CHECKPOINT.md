# Mission052 iter — CONDITIONAL_PASS (local only, production HOLD)

2026-12-25 overnight local-only. No push, no ZIP. GF180MCU 3.3V,
ngspice-42, -40..+105C, Cpg=50pF pg->vdd unless noted. Fixes
Mission050 FAILs. Gates provisional engineering gates, NOT
customer/regulatory specs. CPU shared with parallel missions
(load 10-34); Pool(4), bounded decks, some tran batches killed/
salvaged (preserved in results_s*.json). Measured unless labelled
estimate/analytic.

## 1. Bandgap ss105 servo collapse — FIXED (root cause found)
Root cause was NOT fold-branch starvation (tail6/fold7 margin
variant casc17 made ss105 err -3.0 -> -11.8mV, rejected) and NOT
cascode width (050 casc10). It was bias_gen_lp nb_cascn replica:
R444k into cascode+ref stack leaves nb_cascn undefined-high
(1.90V tt, 2.08V ss105, 2.27V ss-40), pushing servo nd1/nd2 up
into the PMOS cascode-mirror stack (na-nd headroom collapse,
gain/offset fail at ss105 where Vsg stack is largest).
Fix pick **bandgap_casc22** = casc9 + ota_big_hdrm (mirror
m3->m6, cascode-mirror m12->m24, NMOS cascode m4->m2) +
bias_gen_lp2 (replica R 444k->888k ideal R in subckt, replica
cascode m4->m2; nb_cascn 0.82V tt / 0.95V ss105 / 1.31V ss-40).
- PVT op 9 corners: Vref 1.2129..1.2177V, servo err
  -62..-3uV (ss105 -4uV, was -3.0mV; Vref ss105 1.2170V was
  1.2459V FAIL). Box TC tt ~14ppm/K, ss ~21, ff ~15. PASS.
- Idd 80 (ss-40) .. 177uA (ff105), 118uA tt27.
- Line 3.0/3.3/3.6V: 1.2143/1.2154/1.2165V (+3.7mV/V).
- Startup (no Cvref): 1u/20u ramps tt/ss105/ss-40/ff-40 all
  settle 17-44us, peak <=1.240V. **Slow ramp 200u: peak
  1.216V tt / 1.268V ss105** (050: 1.431V FAIL) — nb fix also
  cured slow-ramp overshoot in these decks; POR/bias_valid
  blanking still mandatory (POR42 owner-reserved), settle
  ~108us on 200u ramp.
- 2-stage servo alternative (ota_servo3, casc11/14/18):
  DC excellent (err <50uV PVT, PSRRdc 48dB ss105) but startup
  latch (pg=3.3V, v1 mirror-diode sign error) then sustained
  oscillation (Cc0.1p/Cx variants, peak 3.09V, idd 608uA) and
  PSRR@100k collapse without Cvref — REJECTED, preserved FAIL.

## 2. PSRR@1MHz — FIXED with Cvref=100pF
casc22 + Cvref 100pF vref->vss: PSRR DC/100k/1MHz =
tt27 48.7/56.2/52.0dB, ss105 48.2/56.2/52.0, ss-40
49.0/56.8/51.9, ff105 47.7/53.7/52.4. PASS >=40dB all
(was 18dB @1MHz, 15.6dB DC ss105). Cvref cost: startup
settle 30->180us tt (casc9 control measured; casc22+Cvref
startup NOT re-run — NOT_QUALIFIED), 100pF area not
floorplanned. Without Cvref PSRR@1MHz NOT re-measured for
casc22 (casc9 was 18dB; do not claim).

## 3. Chopped servo flicker — casc23 (casc22 + input/drain NMOS
cross switches W20L1, fchop 25/100kHz, real MOS switches)
- Unchopped noise casc22: 67.1uVrms 1-500Hz tt27 (80.5 ss105)
  FAIL vs <=20uV retained for unchopped (worse than casc9
  61.4: ncascode m2 flicker).
- Chopped noise ESTIMATE (analytic, .noise is LTI and cannot
  show chopping; fit en^2=ew^2+K/f to measured en500/en100k,
  demod factor 0.81): fchop100k en~0.247uV/rtHz,
  1-500Hz ~5.5uVrms tt27, ~7.0 ss105 — PASS vs 20uV estimate,
  NOT measured noise. Tran-noise verification NOT done.
- Ripple MEASURED tran (DC supply, settled): fchop100k
  Cvref100p ripple 2.00mVpp tt / 1.69 ss105, mean shift
  -6.0/-6.6mV vs unchopped (charge injection/Ron, trim-able
  if PVT-stable, only 2 corners measured); Cvref470p ripple
  0.68mVpp mean 1.2099V; Cvref1n 0.57mVpp; Cpg200p no help
  (0.75mVpp). 25kHz ripple worse (2.55mVpp Cvref100p).
  Ripple FAIL retained vs any <0.5mVpp expectation; sync
  fchop to ADC clock / notch / bigger Cvref = system decision.
- Chopped tran MC n=11 tt27 (Cvref470p): mean 1.2141V
  sigma 7.89mV vs unchopped MC n=12 sigma 13.88mV
  (mean 1.2195V) — servo offset mismatch contribution
  removed as expected. Small-n, PNP/R mismatch coverage
  unverified (as 050).

## 4. Chopped driver flicker — ota_drv2_chop (TG input+drain
cross switches, fchop100kHz)
- Unchopped re-measured: en500 121nV/rtHz, flicker 10-500Hz
  5.06uVrms tt27 (050 reproduced).
- Chopped ESTIMATE (same analytic method): en~37nV/rtHz flat,
  10-500Hz ~0.82uVrms — 6.2x better, still FAIL vs 0.2uV
  spec (spec inconsistent with en<=50nV white, referral
  freeze still needed, spec NOT relaxed).
- Ripple/offset MEASURED tran: tt27 offset_mean -0.001mV
  ripple 0.75mVpp; ss105 -0.012mV/0.63mVpp; ss-40
  -0.347mV/1.68mVpp (unchopped op -0.271mV).
- Tran MC n=11 tt27: offset mean -0.064mV sigma 0.574mV
  (unchopped op MC n=11 sigma 0.864mV), ripple mean
  1.08mVpp. Charge-injection floor limits offset sigma.
- Static-phase AC fc 1.00MHz (unchopped 1.00) — chopping
  switches do not degrade fc in this deck; SC kickback/
  settling with chopping NOT re-run NOT_QUALIFIED.

## 5. TC-safe trim — paired R1/R2 FALSIFIED, segmented path
- Paired R1/R2 grid (casc24, r1 70-185u x r2 850-1500u x
  -40/27/105C, 60 op decks): TC-zero locus Vref almost
  invariant (model: a=ln(114/r1) -1..+1 gives V 1.220..1.207V
  at TC~0) — paired trim range only ~+/-7mV for huge R swing,
  cannot cover sigma. REJECTED (bandgap voltage is fixed by
  physics along TC-zero locus).
- R2-only trim casc22 measured: code -16/-8/+8/+16
  (6u/code, LSB 2.29mV): dV -37.0/-18.4/+18.3/+36.4mV,
  box TC 96/44/53/99ppm/K. TC penalty as 050.
- Segmented shunt (Rf vref->vss, ratio TC cancels) analysed:
  unit Rf ~58.8Mohm for 1 LSB — poly area prohibitive.
  Flat-current injection analysed: PTAT/CTAT-shaped dI gives
  same ~99ppm/K at full code; truly flat dI needs extra servo.
  Neither built — NOT_QUALIFIED, area/complexity rejected here.
- Practical pick: chopped servo sigma 7.89mV => R2 trim
  +/-10 codes (+/-23mV = +/-2.9sigma) with TC <=~60ppm/K
  (interp. between measured +/-8 codes), or digital gain cal
  absorbing Vref error (TC then untrimmed ~14-21ppm/K).
  Trim switch Ron/mismatch/area NOT included (ideal length).

## Retained FAIL / NOT_QUALIFIED
FAIL: unchopped BG noise 67.1uV vs 20uV; chopped ripple
0.57-2.0mVpp (Cvref-dependent) + mean shift -4..-6.6mV;
driver flicker chopped est. 0.82uV vs 0.2uV spec (referral
freeze needed); trim TC 96-99ppm/K at |code|=16; 2-stage
servo startup oscillation/latch; FC branch-margin variant.
NOT_QUALIFIED: layout/DRC/LVS/PEX all; chopped noise is
analytic estimate not tran-noise measured; casc22+Cvref
startup settle; PSRR without Cvref for casc22; chop clock
generation/power/area, switch layout, fchop/ADC aliasing;
driver SC settling with chopping; trim switches; Cpg/Cvref
area; bias_gen_lp2 replica R poly realisation (888k ideal);
MC small-n (11-12), PNP/R coverage; comp unchanged from 050.
Production HOLD unchanged. No push, no ZIP (parent).

## Files
run052.py (runner), src/variants052.spice (servo3/chop,
casc11-24, hdrm/marg, bias_gen_lp2, drv2_chop) + 050 src
copies, decks/ logs/ raw/, results_s*.json, summary.json,
MANIFEST.sha256.
Next: (1) tran-noise or PSS/PNoise chopped verification;
(2) ripple: fchop sync/notch/Cvref area decision;
(3) casc22+Cvref startup PVT; (4) driver referral freeze;
(5) then layout.
