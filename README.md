# India Smart Meter SoC — GF180MCU

Open-flow smart meter SoC targeting IS 16444 / DLMS-COSEM, designed
with open-source EDA on the GF180MCU open PDK. Industry-standard PPA
is the top design priority.

## Status (2026-12-17)
- Metrology RTL v3: active/reactive power, Vrms/Irms, PF, frequency,
  anti-tamper neutral-current sums. Verified 0.00011% error @ PF 0.8.
- Calibration gain, creep suppression, tamper flag (meter_post).
- Sigma-delta ADC: 2nd-order behavioural model (<0.07% error),
  sinc3 CIC decimator RTL (1,092 cells), GF180 ngspice flow verified.
- Next: OTA/SC integrator analog design, RV32IMC SoC, DLMS firmware.

## Layout
- `rtl/` metrology engine, post-processing, CIC decimator
- `tb/` Icarus Verilog testbenches
- `adc/` sigma-delta model, ADC spec, ngspice test
- `metrology_model.py` reference model
- `SMART_METER.md`, `SUCCESS_PLAN.md`, `PPA_TARGETS.md` docs

Production path: wafer.space GF180 prototype -> BIS IS 16444 type
testing with meter partner -> GF180 production / TSMC 180 port.
