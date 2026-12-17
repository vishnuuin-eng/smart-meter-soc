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
- SoC top RTL (soc_top.v): metrology chain behind the MMIO register
  map with clock gating + IRQs, verified end-to-end (tb_soc_top,
  tb_soc_cic); GF180MCU 13,440 cells / 0.385 mm2 (synth/PPA_SOC.md).
- CPU SoC (soc_full.v): RV32IMC core (iterative M extension, machine
  IRQ/WFI, C compressed decoder) + bus bridge + metrology MMIO +
  4 KB ROM/SRAM; verified end-to-end incl. WFI wake on window IRQ
  (tb_soc_irq, tb_cpu_m, tb_cpu_c);
  GF180MCU 27,025 cells / 0.730 mm2 (synth/PPA_SOC_FULL_IMC.md).
- Next: PnR of soc_full, gcc rv32imc DLMS firmware boot, OTA/SC
  integrator analog, RTC/UART/SPI/LCD/relay peripherals.

## Layout
- `rtl/` metrology engine, post-processing, CIC decimator
- `tb/` Icarus Verilog testbenches
- `adc/` sigma-delta model, ADC spec, ngspice test
- `metrology_model.py` reference model
- `SMART_METER.md`, `SUCCESS_PLAN.md`, `PPA_TARGETS.md` docs

Production path: wafer.space GF180 prototype -> BIS IS 16444 type
testing with meter partner -> GF180 production / TSMC 180 port.
