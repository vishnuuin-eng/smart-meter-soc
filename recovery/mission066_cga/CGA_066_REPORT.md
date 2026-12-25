# Mission 066 Slice A — CGA per-channel gain + CMS/PQ + dummy switches + class-AB PQ buffer

2026-12-25. **Verdict: FAIL on every variant/corner/channel vs gates. Production HOLD.
Not pushed.** Failures preserved as-run (v1 matrix, v2 sequencing ablation, v3
switch-resize ablation). Evidence gained: per-channel gain fixes the 065 large-step
slew failure; the class-AB buffer drives Cadc 2 pF and 20 pF equally well; the
remaining error is single-ended switch charge injection + AZ-charge corruption +
closed-loop bandwidth, not ADC-cap drive.

## Setup (transistor ngspice-42, GF180, ota_I/bias049 from blocks060.spice)
- Mux slot 407 ns, repeating V(+100 mV)/I(+10 mV)/N(+1 mV), CM 1.65 V.
  12 warmup slots = 4 full V/I/N cycles (periodic steady state; delta vs 065
  vin=0 warmup), 6 measured slots, err = v(adc) − ideal at slot+395 ns.
  Ideal out: V 1.550, I 1.570, N 1.642 V.
- Per-channel gain: Cin1 2 pF cinL–inn always + Cin2 14 pF cinL–cinBr;
  gain8 TG cinBr–inn for I/N (Cin 16/Cf 2, gain −8), dump TG cinBr–vcm for V
  (Cin 2/Cf 2, gain −1). Gain clocks change at slot+10 ns, inside AZ.
  Cf 2 pF, Cl 1 pF, Cadc 2 pF or 20 pF to vcm.
- CMS+PQ as 065: CMS inn–vcm during AZ (0–100 ns), AZ unity fb–inn 0–100,
  amp 100–400, PQ drive–adc 0–290, sample 300–400. TG main W16/32 L0.5.
- Dummy switches: half-size dummy TG (Wn8/Wp16), both terminals shorted to the
  sensitive node, opposite-phase gates, at cinL (az_in, amp_in), inn
  (az_unity, cms, gain8), cinBr (dump), adc (pq, smp).
- Class-AB buffer attempt: PMOS/NMOS source-follower pair (out mn m32/mp m32,
  W320 µm each, L0.5), diode level-shift string dn m8/dp m8 with input at string
  midpoint, bias src PMOS mirror m7 from pb_tail, sink NMOS mirror m4/L6 from
  pb_fold, PMOS bulks to own source (own nwell), NMOS bulks substrate.
  `bufout` = buffer outside loop (Cf/AZ from ota out, PQ/sample from bufout);
  `bufin` = buffer inside loop (Cf/AZ-unity from bufout, PQ/sample from bufout);
  `nobuf` = PQ/sample/Cf from ota out.
- Corners tt27/ss105/ff−40. Gates as tasked: V |err| < 0.1% of 100 mV swing
  = 100 µV; I/N small-channel |err| < 500 µV. (% of swing also reported in JSON;
  note 500 µV on N is 6.25% of its 8 mV swing — gate is a settling target, not
  an accuracy spec.)

## v1 results — err_adc µV [V, I, N] (first measured cycle; cycle 2 within 55 µV)
| Variant | tt27 | ss105 | ff−40 | Idd |
|---|---|---|---|---|
| nodummy_nobuf_cadc2 (control) | −13545, 6300, −8895 | −12688, 23616, −5198 | −14192, −1056, −10840 | 124 µA |
| dummy_nobuf_cadc2 | 1433, 19439, 3381 | 663, 34838, 4686 | 2808, 14734, 4108 | 124 µA |
| dummy_nobuf_cadc20 | 25524, 59254, 6779 | 33014, 66990, 7396 | 19399, 54432, 6744 | 123 µA |
| dummy_bufout_cadc2 | −17203, −53576, −62744 | −22298, −46787, −68559 | −12052, −46905, −52327 | 240 µA |
| dummy_bufout_cadc20 | −17204, −52652, −62280 | −22284, −44721, −67453 | −12059, −46562, −52178 | 239 µA |
| dummy_bufin_cadc2 | −13669, −20158, −22560 | −17695, −38015, −33487 | −9410, −7336, −9945 | 237 µA |
| dummy_bufin_cadc20 | −13784, −31804, −35256 | −18005, −60061, −58098 | −9486, −4569, −8531 | 236 µA |

**PASS/FAIL: 0/126 measured slots pass.** Best single slots cherry-picked across
all v1+v2+v3 variants/corners still fail: V +122 µV (ss105 v2a, gate 100),
I −908 µV (tt27 v2c, gate 500), N +2320 µV (ss105 v3b, gate 500).

## What worked
1. **Per-channel gain fixes 065 slew FAIL.** 065 CMS+PQ V-channel err was
   +570 mV (Cadc20) / +138 mV (Cadc2) tt; now V err is −13.5 mV nodummy /
   +1.4 mV dummy nobuf Cadc2 tt. Output steps between channels are now
   20/72/92 mV instead of 720/72/792 mV. Remaining V error is injection/AZ,
   not slew.
2. **Buffer drive is not the limiter.** Standalone buffer step (±~100 mV,
   Cadc 2 pF and 20 pF, tt/ss): settled to its DC offset by 100 ns, identical
   at 400 ns. In-system bufout Cadc2 vs Cadc20 errors differ <1 mV, while
   nobuf Cadc20 is far worse than Cadc2 (OTA load). Buffer DC offset
   (bufout−inp): tt −0.78…−2.53 mV over inp 1.45–1.75 V (−1.35 mV @1.55,
   −1.93 mV @1.65); ss105 −2.05 mV @1.55, −2.66 mV @1.65; ff−40 −0.75/−1.31 mV.
   Gain ≈0.994. Buffer cost: +113–117 µA (total 0.78 mW vs 0.41 mW nobuf).
3. **Error is systematic/repeatable:** cycle-to-cycle err difference ≤55 µV
   across all v1 decks — per-channel digital offset calibration could in
   principle subtract most of it, but corner/temp drift is mV-scale
   (e.g. dummy_nobuf_cadc2 I: 19.4 mV tt → 34.8 mV ss105), so calibration
   would need periodic background re-cal (known-input mux slot), not one-time trim.

## Root causes (measured, waveform-checked)
1. **Half-size dummy over-injects at inn.** Dummy vs nodummy nobuf Cadc2 tt:
   V −13.5→+1.4 mV, I +6.3→+19.4 mV, N −8.9→+3.4 mV (ss/ff same sign pattern).
   Main TG charge mostly exits the low-impedance side (OTA out/vcm/vin), so
   the inn-side dummy drawing a full half-channel charge from inn
   overcompensates. Estimate: dummy TG channel+overlap charge ~50 fC into
   inn ⇒ ~25 mV on Cf 2 pF per dummy; two AZ dummies (unity+CMS) act together.
   Single-ended injection floor with W16/32 switches and Cf 2 pF is mV-scale;
   <500 µV needs <1 fC net injection — differential cancellation territory.
2. **CMS short fights AZ-unity + buffer/PQ load.** CMS inn–vcm while AZ-unity
   fb–inn is on shorts fb to vcm through two TG Ron. With buffer, inn sits at
   1.6423 V tt (1.6406 ss, 1.6438 ff) instead of 1.65 during/after AZ
   (waveform: inn 1.6413, bufout 1.6328 mid-AZ tt bufin; ~58 µA est. through
   CMS TG). Stored Cf charge is corrupted by that drop ⇒ bufin/bufout errors
   tens of mV despite buffer offset being only ~2 mV. PQ during AZ (0–290)
   likewise lets Cadc charging current drop across AZ/CMS TGs (nobuf Cadc20
   worst). Wang CMS is split-cap common-mode sampling in a differential CGA;
   the 065 single-ended inn–vcm short simplification does not transfer.
3. **Closed-loop bandwidth at gain 8.** ota_I diagnostic: follower offset
   ~0 µV (1.2–2.0 V), Aol 106/105/107 dB, UGB 7.9/7.1/10.0 MHz @Cload 5 pF
   tt/ss/ff, Idd 124 µA. Gain-8 feedback factor β=Cf/(Cin+Cf)=1/9 ⇒ closed-loop
   BW ~0.8 MHz, τ~180 ns; amp window 295 ns ≈1.6τ ⇒ ~20% residual of step +
   injection transient (waveform nobuf tt N: out 1.617 V @+110 ns injection
   dip, 1.627 V @+395 ns vs ideal 1.642). SF buffer inside loop does not raise
   OTA gm/UGB — it is not Wang's Gm1+class-AB Gm2 two-stage.
4. **Switch-size vs AZ-settling tradeoff (v3).** Resizing az_unity to W2/4
   (cinL/adc TG W8/16, no CMS, PQ sequenced 100–290) improves V
   (nobuf tt −1.15 mV, bufin tt −0.20 mV) but I/N collapse
   (nobuf tt I +141.8 mV, N +22.7 mV; bufin tt I −96.7 mV, N −95.7 mV):
   tiny AZ TG cannot discharge Cin14 charge (100 mV across Cin2 after V slot)
   in 100 ns AZ — inn still 1.6354 V at AZ end (nobuf I slot waveform).
   Big AZ TG settles AZ but injects mV. CMS big switch was masking this by
   holding inn at vcm. Fix needs AZ discharge sequencing (cinBr–vcm discharge
   switch during AZ, gain8 connect late/amp-only) + bottom-plate order, not
   just resizing.
5. **More OTA bias alone does not close it.** v3f bufin Cadc2 kscale=3
   (Idd 719 µA tt): err −13.2/−48.1/−42.8 mV tt — still FAIL, inn shifted
   further (1.6353 V). Injection/AZ corruption dominates over UGB.

## v2 ablation (PQ 100–290 amp-only, CMS 0–80 early-off; err µV [V,I,N])
| Variant | tt27 | ss105 |
|---|---|---|
| v2a halfdummy_bufin_cadc2 | −7980, 33608, 38707 | 122, 4278, 18643 |
| v2b nodummy_bufin_cadc2 | −14320, 26626, 30205 | −6462, −3227, 9510 |
| v2c nodummy_nobuf_cadc2 | −9228, −929, −14830 | −8961, 20133, −10348 |
| v2d nodummy_nobuf_cadc20 | 4278, −4809, −49615 | 11680, 6438, −43398 |
| v2e nodummy_bufin_cadc20 | −14390, 26547, 30258 | −6343, −3476, 9574 |
| v2f smalldummy(Wn2)_bufin_cadc2 | −12717, 28326, 32323 | −4813, −1271, 11823 |
| v2g nodummy_bufin_cadc2_smallaz(W4/8) | −3547, −11292, −19245 | −4092, −69057, −33794 |
| v2h nodummy_nobuf_cadc2_smallaz | −2486, 17890, −3520 | −2520, 65991, 7131 |
(ff−40 v2b: −21435, 34663, 30893; v2e: −21492, 34655, 30899.) Sequencing PQ/CMS
alone does not fix it; inn in bufin stays 1.6423 V tt — AZ equilibrium itself
is corrupted/shifted, 20 ns CMS-off recovery insufficient.

## v3 ablation (no CMS, resized switches, PQ 100–290; err µV [V,I,N])
| Variant | tt27 | ss105 | ff−40 |
|---|---|---|---|
| v3a nobuf_cadc2 | −1150, 141801, 22669 | −460, 225617, 35638 | −1141, 69189, 15270 |
| v3b bufin_cadc2 | −198, −96713, −95706 | −10507, −38010, 2320 | −7159, 77512, 5307 |
| v3c bufin_cadc20 | −193, −97047, −96020 | −10496, −37537, 2771 | — |
| v3d nobuf_cadc20 | 22966, 59397, 8045 | 41877, 96451, 39651 | — |
| v3e bufin_cadc2_halfdummy-of-resized | 449, −96449, −93543 | −9739, −37002, 2737 | — |
| v3f bufin_cadc2_kscale3 | −13206, −48093, −42809 | −16669, −14464, −10751 | — |

## Recommended next slice (in order)
1. **Differential CGA** (fully-diff OTA + matched Cin/Cf/switches + CMFB):
   injection/clock feedthrough become common-mode; this is how Wang/Danesh
   reach µV. Single-ended Cf 2 pF cannot reach 500 µV/100 µV raw.
2. Proper split-cap CMS + bottom-plate sequencing + AZ discharge switches
   (cinL/cinBr both to vcm during AZ, gain8 connect after discharge);
   dummy sized by measured charge split (≪half at inn), not half-size rule.
3. Two-stage Gm1 + class-AB Gm2 inside loop (buffer with gain, compensated),
   no CMS short; target UGB ≥20 MHz at β=1/9 or accept longer amp window /
   lower mux rate for I/N slots.
4. Per-channel background offset calibration slot (vin=vcm per gain) in DSP —
   systematic repeatability ≤55 µV cycle-to-cycle supports it; drift tracking
   required. Decide if gates are raw or post-calibration.
5. Cap scaling trade study (Cf 2→8 pF, Cin 16→64 pF: injection err /4,
   area/UGB cost) only if differential is rejected.

## Files
- `scripts/run066.py` (v1 matrix + buffer DC/step), `scripts/run066_v2.py`,
  `scripts/run066_v3.py`, `scripts/run066_diag.py` (OTA follower/AC)
- `decks/*.spice` (66 decks), `results/*.log` (66 logs + AC wrdata)
- `results/results066.json`, `results/results066_v2.json`,
  `results/results066_v3.json`, `results/ota_diag066.json`
No push. No deck was tuned after its matrix ran; v2/v3 are separate ablations.
