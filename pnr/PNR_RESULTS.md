# chip_top local PnR — milestone 5z (2026-12-18)

Route: LOCAL tools only (user decision 2026-12-18, GitHub Actions
rejected). Install: `pnr/install_tools.sh`; run: `pnr/run_pnr.sh`.
Toolchain on this VM: LibreLane 3.0.17, OpenROAD (lln-openroad
26.4.post5), pyosys-backed yosys shim, Magic 8.3.715 (built into
~/workspace/tools/magic; apt 8.3.105 cannot parse the GF180 tech
file), KLayout 0.30.9 (apt 0.28.16 crashes on the GF180 DRC deck),
netgen (lln-netgen). Full GF180 PDK via Ciel
(354ca965b3ea7bc881dc849e27f00d1e1d7a2376, all libraries, ~4.3 GB at
~/workspace/pdk). VM replacements wipe apt installs; the install
script reproduces them. Note: the stock apt mirror
mirror.cogentco.com hangs; script removes it.

Flow proven end-to-end first on a tiny adc_timing design: routing
DRC, XOR, Magic DRC, KLayout DRC, netgen LVS all clear.

## Design under PnR

`rtl/chip_top.v` (new): soc_full (USE_CIC=0) + adc_timing in the
mclk domain + 3x CIC decimators (V/I/I-neutral) + toggle
synchroniser CDC into the clk domain.

- Clocks: clk 10 MHz (firmware/RTL defaults preserved), mclk
  13.1072 MHz = 16 x 819.2 kHz ADC fs, rtc_clk 32.768 kHz.
  Unifying on 13.1072 MHz was rejected: it would retime the relay
  1 kHz tick by ~+31% and disturb UART/LCD/SPI defaults.
- Pins: 63 signal pins for the digital core (clocks/reset 4, UART 2,
  SPI 7, LCD 37, relay 4, ADC digital 8, cpu_fault 1). After
  analogue integration ~55 + analogue sense + power/ground. LCD is
  the pin-count lever for a 48-I/O slot.
- cic_decimator gained an `en` clock enable: without it, at
  clk=10 MHz each 819.2 kHz bit would be integrated ~12 times.
- tb_chip_top PASS (density 3/4, 1/4, 1/2 bitstreams ->
  +65536/-65536/0 counts, phi non-overlap, latch_en inside phi2).

## Memory macros

Chosen: gf180mcu_ocd_ip_sram__sram1024x8m8wm1 (301.30 x 515.81 um
= 0.1554 mm2 per 1 KB). imem 8 KB = 8 macros, dmem 4 KB = 4
macros; total macro area 1.865 mm2. GF foundry 512x8 tiling would
be ~5.03 mm2 (2.7x worse) — rejected on PPA.

- Synchronous macro interface: CPU fetch gained a wait cycle
  (fetch_wait), dmem loads one wait cycle via bus_ready; MMIO and
  stores zero-wait. +1 cycle per instruction fetch and per dmem
  load by construction; no new CPI measurement yet.
- OPEN BLOCKER: imem is SRAM, so firmware needs a boot load path
  (SPI boot loader + small boot ROM, mask ROM, eFuse...). No load
  port is wired yet; do not tape out until closed.

## Synthesis PPA (chip_top)

gf180mcu_as_sc_mcu7t3v3 (3.3 V library, matches analogue AFE and
OCD SRAM corners; pre-5z numbers used gf180mcu_fd_sc_mcu7t5v0 at
1.8 V liberty and are not directly interchangeable):
29,496 cells / 0.992 mm2 logic cell area (excl. SRAM macros).
Logic + macros = 2.857 mm2.

Bug found by PnR STA and fixed: soc_top gated the DSP clock with
`clk & ctrl_enable` (flop output) — glitchy gated clock, mid-PnR
hold slack about -48 ns. Now latch-based clock gating
(ctrl_en_latched updates while clk low).

## Floorplan / PnR

Die 2600 x 2600 um (6.76 mm2), core 2400 x 2400 um (5.76 mm2),
~50% utilisation before fill/PDN/CTS. PL_TARGET_DENSITY_PCT 55.
Macros in 4 columns (x = 150/600/1050/1500) x 3 rows
(y = 150/750/1350), orientation N. No pad ring yet.

Global routing: 14.30% total usage (Metal2 17.37%, Metal3 24.69%,
Metal4 10.15%, Metal5 5.71%), no congestion overflow, wirelength
4,421,331 um, 41,306 routed nets (first macro arrangement;
re-measure on final run).

Mid-PnR STA (nom tt 3.30 V, pre-detail-route): setup worst slack
+59.96 ns on the 100 ns clk period. Hold worst slack -1.84 ns was
an SDC artifact (async rtc_clk input with zero clk-domain input
delay into a synchroniser flop); chip_top.sdc now false-paths
rtc_clk/v_bit/i_bit/in_bit. Post-route ss/ff STA still to collect.

Power (mid-PnR, default activity, tt): 70.1 mW total, of which
macro internal 45.8 mW (65%) and clock network 16.9 mW (24%).
Default-activity estimate only — not measured silicon power, and
macro activity assumptions dominate; treat as an upper-bound
placeholder until activity-annotated analysis.

## Known open items (honest limits)

- SRAM macro power hookup NOT yet proven: PSM reports macro
  VDD/VSS unconnected (608,792 power-grid violations deferred by
  the checker). OCD macro power pins are small Metal3 tabs at the
  top-left corner plus Metal1/Metal2 perimeter rings in the LEF;
  the custom macro-grid straps (pnr/pdn_cfg.tcl, Metal4/Metal5
  strap pair at offset 6.8 um over the tabs) have not produced a
  via connection to the tabs. LVS from final GDS is the decisive
  check. Do not claim macro power connected until PSM/LVS say so.
- Detailed routing is slow on this VM (1.5 CPU): iteration 0 takes
  ~35 min and shows ~3k violations per macro row (Metal2 shorts /
  spacing dominate in the first run: 6,390 shorts, 3,781 spacing).
  Macro PDN strap pitch was relaxed 100 -> 1000 um (one strap pair
  per macro) and macro columns spread to widen channels.
- Digital core only: no pad ring, ESD, analogue layout,
  mixed-signal top, or board timing. I/O delays are placeholders.
- Boot-load path for SRAM imem unresolved (above).
- DLMS association/security/load-profile, spec verification and
  BIS path remain future work.

## Regressions (2026-12-18, final RTL state)

tb_chip_top, tb_soc_cic, tb_adc_timing (353 checks), tb_soc_full,
tb_cpu_c, tb_soc_irq, tb_soc_fw, tb_soc_dlms — all PASS.
