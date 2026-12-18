# SPI boot loader — milestone 5aa (2026-12-18)

Closes the 5z tapeout blocker: imem is SRAM (OCD macros), so the
firmware needs a load path at power-on. Chosen on PPA: a small
hardware FSM (`rtl/boot_loader.v`) reading the external SPI NOR
flash on CS0 — the same flash the SPI peripheral uses for
load-profile storage. No boot ROM macro, no extra pins, CPU held
in reset until a CRC-verified image is in imem.

## Design

- Flash layout: two A/B image slots (A @ 0x000000, B @ 0x020000,
  64 KB erase-block aligned) for safe field update: DLMS image
  transfer writes the inactive slot with a higher sequence
  number and reboots; a corrupt/interrupted write falls back to
  the previous slot.
- Slot format: 16 B header (magic `SMET`, image length, 16-bit
  sequence, CRC-32/IEEE of image) + image bytes (<= 8 KB).
  Pack with `fw/pack_boot_image.py` (verified against the real
  4,364 B `soc_fw.bin`: header CRC matches `binascii.crc32`).
- Boot sequence: 1 ms flash power-up delay, read both headers,
  pick valid slot with higher seq (tie -> A), stream image into
  imem via the new imem write port while computing CRC-32,
  verify; on CRC failure try the other slot; if neither works,
  retry the whole sequence 3x, then `boot_fail` (drives the
  `cpu_fault` pin) with the CPU still held — a meter that cannot
  verify its firmware must not run unverified code.
- SPI: mode 0, SCK = clk/2 = 5 MHz, cmd 0x03 + 24-bit address.
  Boot of the 4,364 B firmware: ~80k cycles ≈ 8 ms.
- Integration: `soc_full` parameter `BOOT_ENABLE` (0 = imem
  preloaded, simulation testbenches unchanged; `chip_top` sets
  1 for silicon). Boot loader owns the SPI pins until
  `boot_done`, then the SPI peripheral takes over. `imem_rom`
  gained a write port (macro GWEN/WEN/D/A mux; behavioural model
  writes the array).

## PPA (gf180mcu_as_sc_mcu7t3v3 tt, yosys)

- boot_loader: 0.0380 mm2 (324 flops). First cut storing both
  full headers + sel/other copies measured 0.0658 mm2 / 557
  flops; slimmed to len/seq/crc/valid per slot with
  combinational sel/other muxes (-42%).
- chip_top logic-only (SYNTH, memories off): 1.060 mm2 with the
  first-cut loader, ≈1.032 mm2 with the slim loader, vs 0.992 mm2
  logic at 5z — boot costs ~+4% logic area, no ROM macro
  (a mask ROM would also freeze firmware at tapeout).
- Power: active ~8 ms at boot only, then fully idle (no clock
  gating needed; FSM parks in ST_DONE, SCK/CS static). Leakage
  of 0.038 mm2 of 3.3 V logic is negligible vs the 1.71 mW AFE.

## Verification

`tb/tb_boot_loader.v` (soc_full BOOT_ENABLE=1 + SPI NOR flash
model; test program writes a slot marker to dmem): PASS —
CRC-32 standard vector, A-only boot, B-newer wins, B-corrupt
falls back to A, A-newer wins, both-erased asserts boot_fail +
cpu_fault with CPU never running.
Regressions PASS: tb_chip_top (ADC path; CPU held in boot with
miso=0), tb_soc_full, tb_soc_fw (P_CAL path unchanged),
tb_cpu_c.

## Honest limits

- CRC-32 is integrity, not authenticity. Production needs a
  signature check (Ed25519 in a mask-ROM first stage or
  eFuse-keyed HMAC) before BIS/DLMS security sign-off — product
  decision, not assumed here.
- Sequence wrap after 65,535 updates; non-issue at meter
  firmware-update rates.
- Flash write/erase for field update is firmware work (SPI
  peripheral + DLMS image transfer, still pending); the loader
  only reads.
- PnR: `boot_loader.v` added to `pnr/config.yaml`; the DRT run
  resumed this step is on the pre-5aa netlist, so the next PnR
  run must re-synthesise with the loader included.
