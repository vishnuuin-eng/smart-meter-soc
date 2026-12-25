# Success plan (STAGED DRAFT, Mission063 Batch1, 2026-12-25)

> No SUCCESS_PLAN.md existed (verified). SOC_PLAN.md (2026-12-17) is
> stale history (64 KB SRAM / 8 KB ROM estimates). This draft states
> current success criteria only; it relaxes no gate.

## Done when (all, evidence-backed)
1. Analog: OTA/PGA/BG/comparator/ADC meet provisional gates at
   -40..105 C incl. MC, tran-noise (flicker/chop residual), RC-PEX
   post-layout; 20 mV path closed via PGAx8 + sensor freeze.
2. Physical: AFE layout DRC/LVS clean at die level (density+fill),
   keepout fit proven (>=18.7k um2/OTA restatement), digital detailed
   routing 0 violations, STA/EM/IR/DFM clean, RTL freeze signed.
3. Digital/FW: DLMS HDLC/GET/SET/load-profile/security verified,
   firmware fits 16 KB imem + overlay with reserve, POR/bias_valid
   qualified (POR42 owner gate), bias_valid gating before metering.
4. System: energy accuracy vs IS 16444 class limits with sensor
   phase/gain + temp drift budgeted; competitor PPA table done.
5. Repo: fresh-clone reproduction (requirements, no absolute paths),
   manifests rehash clean, README/gate/PPA current.
Owner-reserved: production adoption, freeze signing, tapeout, paid
resources, foundry send, spec relaxation. Until then: CONDITIONAL_PASS
checkpoints, production HOLD.


---

## Original (unchanged, for reference)

# Smart Meter SoC — Integration Plan v0.1 (GF180MCU)

Date: 2026-12-17. Builds on metrology_v4 + meter_post_serial.
PPA is the top priority: every block below carries a cell/area/power
budget and a clock-gating story. Numbers marked (est) are pre-synthesis
estimates to be replaced by GF180MCU PDK synthesis numbers (next step).

## Block diagram (text)

    Sigma-delta ADC (analog, separate workstream)
      V, I-phase, I-neutral @ 6.4 kHz decimated samples
        |
        v
    +---------------------+      window_done IRQ
    | metrology_v4        | --------------------+
    |  HPF x3, P/Q/V2/I2/  |                     |
    |  IN2 sums, freq,    |                     v
    |  Q warm-up gating   |               +-----------+
    +----------+----------+               | RV32IMC   |
               | window sums              | CPU       |
               v                          | DLMS/COSEM|
    +---------------------+               | tariffs,  |
    | meter_post_serial   |               | load prof.|
    |  gain (bit-serial), |               +-----+-----+
    |  creep, tamper      |                     |
    +----------+----------+        SRAM 64 KB, SPI flash/FRAM
               |                   RTC (32.768 kHz, TCXO-comp)
               v                   UART x2 (optical + comms), SPI, I2C
    MMIO registers (meter_regs.h)  LCD driver, relay driver, WDG,
                                   tamper inputs, AES-GCM (DLMS sec)

## Clock / power domains (PPA)

- Metrology domain: gated clock, runs only during the 5-phase FSM per
  sample (6.4 kHz x 6 cycles = 38.4 kHz of active cycles). Idle between
  samples = clock gated. HPF updates at sample-accept only.
- CPU domain: 16 MHz target (est), clock-gated in WFI between windows
  (2 s window period; DLMS work is bursty). Sleep current dominated by
  RTC domain (~uA class, est).
- RTC domain: always on, 32.768 kHz.

## Register interface

See fw/meter_regs.h. Key points from the v4 fixes:
- Q average uses Q_COUNT (terms accumulated), not WINDOW. First window
  after reset: Q_COUNT = WINDOW-31 (warm-up terms excluded).
- First window after reset must be discarded by firmware (HPF settling,
  ~3 tau = 2 s). STATUS.FIRST_WINDOW flag / simply drop window #1.
- meter_post_serial: result_valid 17 cycles after window_done; p_cal is
  already gain-scaled and creep-zeroed by hardware.

## Firmware skeleton (fw/)

- main.c: window ISR flow — read sums, drop first window, hand to
  DLMS object update, energy accumulation, tamper event log.
- dlms_model.c: COSEM objects (Clock, Active energy import 1.0.1.8.0.255,
  reactive/apparent, load profile stub, event log stub). Tariff/ToD and
  prepaid are stubs with TODOs — they need product decisions, not RTL.

## PPA budget (estimates, GF180MCU generic-cell equivalents)

| Block              | Cells (est) | Notes |
|--------------------|-------------|-------|
| metrology_v4       | 11,349 (measured, generic) | v3 was 9,335; triple HPF + saturation + Q gating = +2,014 |
| meter_post_serial  | 3,088 (measured, generic)  | was 8,276 combinational (v1) — bit-serial FSM, −63% |
| RV32IMC core       | 15k-25k (est) | core-dependent (NEORV32/VeeR class) |
| SRAM 64 KB         | (macro)     | sized for DLMS stack + 35-day load profile buffer in ext. flash |
| RTC/UART/SPI/LCD   | ~5k (est)   | simple UARTs, no FPU |
| **Digital total**  | **~35-45k cells + SRAM** | est. 0.6-1.0 mm2 digital in GF180MCU (est) |

Power (est): metrology active only 38.4k cycles/s → sub-mW dynamic;
CPU bursts at 16 MHz for DLMS comms; sleep (RTC only) uA class.
All estimates to be replaced by PDK synthesis + power analysis.

## SoC top RTL (milestone 5c, 2026-12-17)

`rtl/soc_top.v` wraps metrology_v4 + meter_post_serial behind the
fw/meter_regs.h register map: zero-wait-state MMIO bus (byte offsets
identical to the header, so fw/main.c runs unchanged), STATUS.done /
STATUS.first sticky bits (write-to-clear, as firmware does), FLAGS
valid/creep/tamper latched from meter_post_serial, irq_window /
irq_result outputs, and DSP clock gating (`clk & ctrl_enable`).
Optional USE_CIC=1 instantiates 3x cic_decimator for sigma-delta
bitstreams (819.2 kHz -> 6.4 kHz). Verified: tb_soc_top.v PASS
(20 checks incl. Q_COUNT=225 first-window warm-up gating and
bus-programmed creep zeroing); tb_soc_cic.v PASS (10 decimated
samples / 1400 clocks). GF180MCU synthesis: 13,440 cells /
0.385 mm2 (glue ~0.006 mm2 over the bare chain); details in
synth/PPA_SOC.md. Remaining for the full SoC: RV32IMC core + bus
bridge behind this same MMIO interface.

## CPU integration (milestone 5d, 2026-12-17)

`rtl/soc_full.v`: cpu_rv32i (RV32I multicycle, TT-project proven) +
bridge + soc_top MMIO + imem_rom 4 KB + dmem_ram 4 KB @0x1000-0x1FFF.
Zero-wait-state; MMIO at 0x40000000 (meter_regs.h unchanged).
tb_soc_full PASS (firmware polls STATUS.done, reads P_SUM via MMIO,
stores to SRAM). GF180MCU logic: 19,885 cells / 0.573 mm2 (memories
blackbox). Limits: no M/C extensions, no IRQ/WFI (polling at 2 s
window rate), SRAM macros + PnR pending. Details: synth/PPA_SOC_FULL.md.

## Next steps (in order)

1. GF180MCU PDK synthesis of metrology_v4 + meter_post_serial (PPA numbers). [done, 5b]
2. DLMS firmware: real COSEM object model + HDLC/COSEM APDU skeleton.
3. RV32IMC core selection + SoC RTL top (bus, MMIO, IRQ). [MMIO top done, 5c; CPU+bridge done, 5d — M/IRQ/WFI next]
4. Sigma-delta ADC AFE (analog workstream, already started).
5. PnR of soc_full for post-layout PPA/STA.
