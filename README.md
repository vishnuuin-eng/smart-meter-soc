# India Smart Meter SoC — GF180MCU

Open-flow smart meter SoC targeting IS 16444 / DLMS-COSEM (IS 15959),
designed with open-source EDA on the GF180MCU open PDK.
Industry-standard PPA is the top design priority.

## Status (2026-12-19)

- **Metrology:** active/reactive/apparent power, Vrms/Irms, PF,
  50 Hz frequency, neutral-current anti-tamper, calibration gain,
  creep suppression. Verified 0.00011% power error @ PF 0.8,
  robustness suite (low PF, harmonics, DC offset, 49.8 Hz) passing.
- **CPU SoC:** RV32IMC core (iterative M extension, C decoder,
  machine IRQ/WFI), 16 KB imem + SRAM, SPI boot loader (A/B slots,
  CRC-32, fallback), RTC / UART (optical + comms) / SPI / LCD /
  relay peripherals. Logic ~0.966 mm², firmware 16,059 B.
- **DLMS/COSEM firmware:** HDLC, GET, load profile, association
  (LLS/HLS-GMAC), security suite 0 with hardware AES-128
  accelerator, TRNG, power-fail-safe SPI-flash profile storage.
  SPI overlay/XIP planned for rare SET/block/event paths.
- **Analog AFE:** 2nd-order sigma-delta ADC at transistor level
  (folded-cascode OTA v3, offset 0.00/−0.18/0.00 mV tt/ss/ff,
  SC integrator, comparator, bandgap ±29 ppm/K), sinc3 CIC
  decimator. 3-channel (V / I-phase / I-neutral) replication
  verified tt/ss/ff: **4.77 mW tt measured**. SNDR/ENOB,
  Monte Carlo, analog layout/LVS/PEX still open; 0.33 mm² south
  keepout reserved in the floorplan.
- **Physical:** die 3.3×3.3 mm, pad ring/ESD placed, post-CTS STA
  tt +53.9/+0.15 ns. DRT-0218 guide failure root-caused (core-edge
  zero-capacity tiles) and fixed by 30 µm core inset — GRT
  congestion 17,533 → 0, detailed routing restarted.
  DRT convergence, SRAM macro PDN proof, post-route STA/DRC/LVS
  and EM/IR+DFM still open. Full IS 16444 compliance not yet
  verified — no tapeout or BIS claim yet.

## Layout

- `rtl/` — metrology, RV32IMC CPU, peripherals, AES-128, TRNG,
  boot loader, chip_top / chip_pads
- `tb/` — 33 Icarus/Verilator testbenches plus `.hex`/`.vh`
  test vectors (checked in, fresh clone can run them)
- `adc/` — sigma-delta AFE schematics (ngspice), results docs
- `fw/` — DLMS firmware, host tests
- `pnr/` — LibreLane/OpenROAD place-and-route, `PNR_RESULTS.md`
- `SUCCESS_PLAN.md` — milestone log (5a–5aq) with PPA per step

## Running the testbenches

Verilator regression (lint + all benches), from repo root:

```bash
bash tb/run_verilator.sh
```

Individual benches run under Icarus Verilog; vector files live in
`tb/*.hex` / `tb/*.vh` alongside the benches that consume them.

## Production path

wafer.space GF180 prototype → accuracy bench / eval board →
BIS IS 16444 type testing with a meter-manufacturer partner →
GF180 production, RTL kept portable for a TSMC 180 port at
crore-scale volumes.
