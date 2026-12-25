# Mission 066 slice C — mux noise + layout proof + decision

2026-12-25. Analysis/behavioral only, production HOLD, no push.
Inputs: Mission 064 `AFE_TOPOLOGY_ANALYSIS_064.md` + CSV, Mission 065
`PAPERS_065_REPORT.md`. **All derived numbers are ESTIMATE/arithmetic, not
transistor sim, not layout.** Retained FAILs unchanged: flicker fnoicor=1,
20 mV SNDR, tran-noise, large-step slew, charge injection, below-GND CM,
POR42, sensor/referral freezes. Script: `scripts/mux_noise_layout066.py`;
results: `results/mux066_results.json` + CSVs + `floorplan066.svg` (no fills).

## 1. Mux noise budget @20 mVpk, SNDR 85 dB, 500 Hz

- Budget verified: nd ≤ 20mV/√2 / 10^(85/20) = **0.795 µVrms**
  (35.6 nV/√Hz flat, brickwall 500 Hz; OSR 819).
  Mux preserves Fs/ch 819.2 kHz only if total clock 2.4576 MHz (slot 407 ns) holds.
- kT/C differential @105 °C: Cs32 pF = **0.631 µVrms** (79% of budget
  in voltage, 63% of power); Cs16 = 0.893 (alone >budget), Cs48 =
  0.515, Cs64 = 0.446. Single-ended Cs16 = 0.631
  at CMRR cost. kT/C already includes switch-noise folding — Ron noise not added again.
- OTA white, sampled/aliased (model: gain 8, NG/G=1.125, fcl=UGB/9, per-sample
  var (en·1.125)²·(π/2)fcl averaged over OSR): alias power factor π·fcl/Fs_ch
  = 3.34 at UGB 7.84 MHz ss105 (fcl 0.87 MHz). en=8 nV/√Hz → 0.367 µVrms sampled
  vs 0.179 continuous-only. **en ceiling ≈ 9.6 nV/√Hz**
  at UGB 7.84 MHz with nominal other terms; upsizing OTA for 3× clock raises fcl
  and alias factor, so en must fall via gm/power or budget breaks (en8 @UGB15M
  scenario total 0.834 µV, FAIL(est)).
- Flicker: cap-share/CGA refers OTA noise ×1.125 to input vs /8 behind resistive
  PGA×8 — **9× (19.1 dB) more exposure; chopping must supply it.** Ideal-chop
  residual is small (en8, fc10 kHz, fchop 409.6 kHz → ~0.03 µV) but that is a
  lower bound: ripple/injection/settling set the real residual and **fnoicor=1
  FAIL is retained** — this arithmetic does not retire it. Tran-noise/PSS+PNOISE
  (064 sim 3) still decisive.
- Nominal RSS scenario (en8, UGB7.84M, flicker resid 0.10, ripple 0.10,
  xtalk 0.05, quant 0.08, DAC/ref 0.10 µV allocations): **0.757 µVrms,
  SNDR20 85.4 dB, margin 0.43 dB — PASS(est) only.**
  en12 fails (0.861 µV), Wang-density en19 fails hard
  (1.096 µV). Residual allowance after nominal ≈
  0.245 µVrms for everything unmodelled.
- Anti-alias open: SC input aliases sensor noise near Fs_ch harmonics into
  500 Hz (no inherent AA unlike CT); AA network unsized, mux+AA area allowance
  is only the 2,433 µm² remainder (see §4).

## 2. Phase compensation, sequential V/I sampling

- Skew 407 ns (V–I) = 0.00732° @50 Hz, 0.293° @2 kHz; 814 ns (V–N) double.
  Uncompensated power error @50 Hz, 407 ns: PF0.5 -0.0221%,
  PF0.1 -0.1272%, PF0.05 -0.2553%.
- Fractional-delay comp (delay = 1/3 sample @819.2 kHz): Lagrange order ≥3,
  even 16-bit coefficients, leaves sub-µrad phase residual to 2 kHz — **filter
  math is not the limit** (full table in JSON). Binding term is analog
  group-delay mismatch/tempco between slots: 5 ns residual → 0.0016% @PF0.1;
  50 ns → 0.016% @PF0.1. Harmonic power error after comp scales the same way;
  uncompensated harmonic terms are in JSON (fh=5%, PFh=0.1, h=40 worst ≈
  -0.2544% of fundamental).
- Risks: demux off-by-one slot reintroduces full 407 ns; harmonics >500 Hz need
  comp before decimation if harmonic power is metered (owner spec question).

## 3. Crosstalk / memory — binding analog risk

- From 065 (CGA gain8, Cadc20 pF, tt): alpha = error/step ≈ base 0.114,
  **CMS+PQ 0.0027**, CMS+PQ+DF 0.0029, Cadc2 pF 0.0115. Caveat: 065 large-step
  slew FAIL contaminates these — upper-bound indicators, not clean coefficients.
- Requirement (064 sim 1): <0.4 µVrms on 20 mV ch with 181 mV V–I step ⇒
  **alpha < 2.2e-6 (−113 dB)**; 0.1%-of-20 mV ⇒ alpha < 1.1e-4. At alpha=0.0027
  error = 489 µVpk on I (2.4% of 20 mVpk); digital cal removing 99%
  leaves 4.9 µV, 99.9% leaves 0.49 µV — cal alone does not close it unless
  alpha is stable to <0.1% over temp/amplitude (unproven).
- Settling-only alpha=exp(−t/τ): t=180 ns, UGB7.84M (τ183 ns) → 0.37; UGB23.5M
  (τ61 ns) → 0.052. Pure settling cannot reach 2.2e-6 in-slot (needs τ<13.8 ns
  @180 ns) — **CMS/AZ reset + per-channel state caps + PQ must break memory
  structurally**, and that is exactly what 065 showed partially (90 mV→2.1 mV)
  but not to metrology level. Injection: 31 µV/fC on Cs32 pF; 065-implied
  ~18 fC systematic ⇒ dummy switches/smaller TG mandatory. Charge sharing
  Cp0.5 pF/Cs32 pF = 1.54% if mux node unreset.

## 4. Floorplan geometry proof (1650×200 µm, no fills)

- Blocks reconciled exactly: 064 option 6 249,926 + 065 adds 23,000
  (CMS 3k + PQ 15k + BG notch 5k) = **272,926 µm², 82.7% of 330k keepout,
  spare 57,074 µm².** Decomposition in `floorplan066.csv`; mux+AA 2,433 µm² is
  an arithmetic remainder, not a sized block — flag.
- Two-shelf packer (shelf h 92 µm, 12 µm routing channel, 2 µm margins, 4 µm gaps; 2+92+12+92+2=200):
  shelf A signal 134,000 µm² (occupancy 88.3%, right edge
  1486.52 µm), shelf B shared+PQ 138,926 µm² (91.5%, right edge
  1536.06 µm). **Overlaps 0, out-of-bounds 0** at scale 1.0/gap 4 µm.
  Sensitivity (JSON): area breakeven 1.209×, but this shelf assignment overflows
  at uniform scale ~1.07× (shelf B) / 1.11× (shelf A) — repacking/spill to east
  spare needed well before area breakeven.
- **Honest label: geometry proof only — NOT GDS/DRC/LVS/PEX.** Rectangles assume
  compact estimates include internal routing/whitespace/dummies/guards; poly/COMP
  density inside blocks unknown (GF180 COMP ≤70% global, Mission 039, unchecked).
  Shelf occupancy 88–92% leaves inter-block routing only in channel + east spare.
  If aux 25k / switches 8k compact estimates (vs 86k/15k drawn) miss, fit claim
  weakens first here. Parallel cap-share 406,926 µm² = 123% of keepout — geometry
  impossible without keepout repartition, no packer needed.

## 5. Decision matrix (gates first, score second)

| Option | Area µm² EST | vs 330k | Power mW | Area gate | Score/5 |
|---|---:|---:|---|---|---:|
| 0 Baseline drawn MOS parallel | 1,273,599 | +943,599 | 4.77–4.77 measured tt | FAIL | 2.65 |
| 0b Baseline compact MOS parallel | 687,426 | +357,426 | 4.8–4.8 EST | FAIL | 2.4 |
| 1 CCIA T-cap parallel | 513,426 | +183,426 | 2.4–3.6 EST | FAIL | 2.9 |
| 2 CT SDM parallel | 439,926 | +109,926 | 1.8–2.4 EST optimistic | FAIL | 2.7 |
| 5 Cap-share Cs32 parallel | 406,926 | +76,926 | 2.5–3.5 EST | FAIL (+76,926; fits only if LDO/BG excluded) | 3.2 |
| 3 Mux current PGA+DSM chain | 323,426 | -6,574 | 1.8–2.5 EST 3x clock | PASS thin (-6,574) | 3.3 |
| 6 Mux + cap-share Cs32 (064) | 249,926 | -80,074 | 1.2–2.0 EST | PASS (-80,074) | 3.9 |
| 6+065 Mux+CGA/CMS/PQ/BG-notch | 272,926 | -57,074 | 1.4–2.4 EST (+PQ buffer) | PASS (-57,074) | 3.75 |
| 6+065+CbM stimulus driver | 312,926 | -17,074 | 1.5–2.6 EST | PASS thin (-17,074) | 3.2 |
| 7 Mux + CCIA chain | 265,426 | -64,574 | 1.5–2.2 EST | PASS (-64,574) | 3.3 |

Weights area .30 / noise .20 / risk .15 / power .15 / phase .10 / requal .10;
scores judgement only, gates override. **Recommendation unchanged from 064/065:
mux + cap-share/CGA (272,926 µm² EST, ~1.4–2.4 mW EST) is the only family that
fits with margin; approve it for the next simulation slice, not production.**
Conditions before any fit/SNDR claim: (1) per-channel gain (V~1) + class-AB PQ +
dummy-switch CGA rerun closing slew/injection (065 next slice); (2) tran-noise
fnoicor=1 closure ≤0.795 µVrms ss105 with margin; (3) crosstalk alpha measured
clean (no slew contamination) vs 2.2e-6 / cal-stability proof; (4) compact-MOS
floorplan proof with fill DRC/LVS for aux/switches (064 sim 7); (5) AA network
sizing. Owner gates still: simultaneous-sampling semantics change, sensor source
impedance/kickback, LDO/BG inside keepout?, harmonic-power metering requirement.
