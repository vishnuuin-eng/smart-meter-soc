# Mission 093 — Complete AFE schematic (one by one)
2026-12-26, GF180 3.3V, schematic only, layout gated, no push, production HOLD, ≤105C. POR42 NOT executed. LDO 2-cap accepted by owner.
Failures retired: 3 schematic-level + 1 candidate-level. AFE NOT closed / NOT_QUALIFIED overall.

## BG — mission093_bg/REPORT.md
- bg092_cand adopted: startup tran MC 48/48, raw nb max +34.7mV ≤50 gate. Seed312 anomaly vref1.1775V oscillating 1/48 root-cause owed.
- Trim: global sigma12.2mV, range +38.5/-35.7 vs 3sigma25.7 thin; keep W9 reject W8.5; const tail ~0.94% global — widen trim range owner decision.
- spc2 margin 44-103mV mismatch-robust; sprefw20 candidate pending AC/tran.
- Brownout comparator candidate trip 3.03/2.90V hyst102-155mV; early-assert hazard, bias_valid=por AND bo AND dwell FSM owed.

## Clock-gen + LDO — mission093_clock_ldo/REPORT.md
- Real clock-gen integrated PGA PASS iref12.5uA Rf16.186k: gain -0.27..+0.34%, asym≤0.399%, ripple26-32mVpp. Lag span14.2ns >6ns budget — pass by centring, DLL optional. Oxide/startup retained.
- LDO final Rz100k+bleed100uA+Rpre5+Cpre/Cout220nF X7R nominal: PSRRmin≥30.2dB, PM≥59 light, Iq551uA, dip≤11mV. Bleeder mandatory. Inrush/MC/noise owed.

## Comparator + tran-noise — mission093_comp_noise/REPORT.md
- Offset sigma0.584-0.610mV, kick MC max CM0.176mV 64/64, CMFB robust; Vid±50mV CM collapse retained.
- System SNDR20 est86.70dB f1 / 87.24 f0 chopped; unchopped flicker FAIL retained. Comparator decision noise risk if Int2 gain low — freeze Int2 gain/swing.

## Next
Seed312 root-cause, trim-range decision, bias_valid FSM, Int2 gain freeze, fold/THD/MC at Rf16.186k, LDO MC/noise, then full AFE PVT/MC. Layout only after schematic pass.
