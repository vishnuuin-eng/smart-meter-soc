# Mission048 comparator + bandgap — CONDITIONAL_PASS (local only, production HOLD)

2026-12-24/25 overnight local-only. No push, no ZIP. GF180MCU 3.3V,
ngspice-42, -40..+105C. Sources copied to `src/` from `adc/`
(comp_latch double-tail, bandgap servo Brokaw + ota_fc_v3 + bias_gen_lp);
originals unmodified. Gates below are provisional engineering gates
derived from the 2nd-order 1-bit SC ADC context (2pF, CM<=1.70V,
~400ns phi2 decision budget), NOT customer/regulatory specs.
Runtime restarted mid-run: ngspice vanished from /usr/bin, restored by
extracting the kept .deb to `~/workspace/tools/ngspice42/`; results
reconstructed from raws/log (`resume048.py`), remaining items then run.
No data fabricated; identical-trial global MC labelled NOT_EFFECTIVE.

## Comparator (comp_latch, fixed-voltage tail fixture pb_t1=vdd-1.15, pb_t2=0.95)
- PVT tt/ss/ff x -40/27/105C x 3.0/3.3/3.6V x Vid 1/5/20mV: **81/81 correct**.
- Delay clk1n->|outp-outb|>vdd/2: tt27/3.3V 111ns @5mV; worst
  **340ns ss/-40C/3.6V @1mV** (outb still 0.93V at 0.90us sample) —
  inside 400ns budget but marginal; Vid<1mV at that corner unmeasured,
  metastability tail not closed. FAIL retained as margin risk.
- CM 0.9/1.2/1.65/1.70/2.1V @5mV tt27+ss105: all correct, 111-191ns.
- Offset MC probit MLE (agauss parse-time => fresh process/trial):
  tt27 mu=-0.22mV **sigma=0.86mV** (n=140); ss105 mu=-0.07mV
  **sigma=0.70mV** (n=84). PASS vs provisional sigma<=2mV.
  (Naive clipped-linear probit gave 1.29/1.39mV — superseded by MLE;
  prior 5aw probit sigma 0.72mV consistent.)
- Kickback, floating input caps (worst case, OTA not holding node):
  2pF CM kick **+17.3..+20.0mV**, differential residual -0.27..-0.36mV;
  0.5pF CM +60..70mV. Differential PASS; CM kick is a system risk vs
  OTA CM<=1.70V if integrator node floats during decision — timing/
  isolation must guarantee OTA holds node or CM headroom absorbs 20mV.
- Energy/decision tt27/3.3V 32.8-34.1pJ (incl. precharge recharge,
  400ns eval); peak i(vdd) ~0.51mA at clock fall (ideal-clock fixture).
  At 819.2kHz x3ch ~84uW dynamic (estimate from measured energy).

## Bandgap (servo Brokaw, + Cpg iteration below)
- Iteration: baseline startup Vref peak 2.53V (1u ramp) / 1.50V (20u)
  FAIL. Adding **Cpg=20pF pg->vdd**: peak 1.216V (1u), 1.218V (20u tt),
  ss105 1.221V, ff-40 1.225V; but ss-40/20u peak 1.291V >1.276
  provisional (+5%). **Cpg=50pF**: ss-40 peak 1.222V PASS, settle1%
  24us. Cpg area (MIM) not yet floorplanned — cost retained.
  All PVT/MC below used Cpg=20pF unless stated; final candidate Cpg=50pF
  needs PVT re-run (DC unchanged: vref identical to <10uV in iter runs).
- **Slow-ramp raw overshoot FAIL retained**: 200u/1m ramps peak
  1.48-1.53V even with Cpg (servo invalid at intermediate VDD~1.6V,
  pg collapses). POR/bias_valid blanking is mandatory: no conversion
  until VDD valid + >=25us dwell (settle1% worst 24us Cpg50 ss-40;
  settle0.1% ~21-22us on 20u ramp). POR42 remains owner-reserved.
- Vref tt27 **1.2162V**, ss 1.2202, ff 1.2179. Box TC -40..105C:
  tt 15.5, ss 19.7, ff 20.0 ppm/K. PASS vs provisional <=50ppm/K.
  Endpoint TC vs 27C worst -39ppm/K (ss60). Idd tt27 131uA/0.43mW;
  ss108/ff166uA; tt105 157uA. Outputs tt27 ibp12.03/ibn11.67/
  icp1 23.96/icn2 17.49uA (targets 12/12/24/18).
- Line 3.0/3.3/3.6V: 1.2111/1.2162/1.2210V = +16.5mV/V.
  **PSRR DC 35.7dB, 100kHz ripple 35.2dB — FAIL** vs provisional
  >=40dB. Cpg 0/20/50pF unchanged (mirror lambda + resistor-fed servo
  bias). Fix path: cascoded mirrors / regulated supply, not yet tried.
- Noise (.noise, nodeset op cross-checked vs tran line sens):
  **81uVrms 1-500Hz, 335uVrms 1-10MHz**; 1.46uV/rtHz @500Hz flicker-
  dominated. **FAIL** vs provisional <=20uVrms in-band. Cvref
  100pF/1nF does not fix in-band (81uVrms unchanged). Fix path:
  larger servo input pair / chopping / reference filtering at DAC.
- MC mismatch n=21 tt27: mean 1.2122V, **sigma 11.2mV (0.92%)**,
  range 1.189-1.242V — trim mandatory for absolute accuracy; untrimmed
  FAIL vs any <=1% absolute gate at 3sigma. Global-variation MC
  NOT_EFFECTIVE (11 identical trials, override did not vary);
  tt/ss/ff corner PVT is the global evidence. PNP/resistor mismatch
  coverage in PDK models unverified — sigma may be understated.

## Layout
NOT_RUN. Schematic does not fully pass (PSRR, noise, slow-ramp raw
overshoot, MC trim, Cpg area), so per mission condition layout/DRC/
LVS/PEX/post-layout were not started. Comparator alone passes
provisional gates except delay margin/kickback-CM system risk.

## Files
run048.py, resume048.py, results.json, summary.json, results_iter.json,
src/*.spice, decks/ logs/ raw/ (71MB raws local), MANIFEST.sha256.
Next: (1) cascoded-mirror PSRR iteration + Cpg50 PVT re-run;
(2) servo flicker reduction; (3) Vref trim range/step design vs
sigma 11.2mV; (4) comparator ss-40 delay sizing (stage2 tail) +
bandgap-fed (not fixed-voltage) tail re-verification; (5) then layout.
Production HOLD unchanged.
