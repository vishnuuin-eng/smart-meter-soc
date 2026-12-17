# Sigma-Delta ADC — GF180MCU smart meter AFE

Reference flow (GitHub, checked 2026-12-17):
- 2AMLogic/sky130-sigma-delta-adc: SC modulator + decimation,
  xschem+ngspice analog, cocotb/Icarus + Yosys/OpenROAD digital,
  behavioural model reconciled with transistor-level corner sims.
- We implement the same structure on GF180MCU:
  spec -> behavioural model -> OTA/integrator/comparator schematics
  (xschem) -> ngspice corners -> layout (Magic/KLayout) -> DRC/LVS
  (Netgen) -> extracted sim -> decimator RTL (done, sinc3 CIC).

## Spec
- 2nd-order switched-capacitor modulator, 1-bit quantizer
- fs = 819.2 kHz, OSR = 128, output 6.4 kHz (128 samples/mains cycle)
- Channels: V, I-phase, I-neutral (time-multiplexed or 3 modulators)
- Target: >=16-bit effective, amplitude error <0.1% over 2000:1,
  Class 1 meter accuracy with margin; SNDR target >= 85 dB in-band
- Behavioural model: sd_model.py, error <0.07% amp 0.01-0.8 (verified)
- Decimator: rtl/cic_decimator.v sinc3, 1,092 cells (verified synth)

## Blocks to design
1. OTA (folded cascode, GF180 3.3V devices) — gain >60dB, GBW >10MHz
2. SC integrator (coefficient 0.5, bottom-plate sampling)
3. Comparator (dynamic latch) + non-overlapping clock generator
4. Bandgap reference + bias
5. Modulator top + decimator integration, corner sims (tt/ss/ff, -10..60C)
