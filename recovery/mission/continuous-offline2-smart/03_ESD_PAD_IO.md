# 3 — ESD / pad / IO contract

Offline contract only. No pad sim, PnR, ESD test or package selection
performed. ESD/EMC numeric levels are **TBD-licensed (D-06)** and
foundry-qualification items — none claimed or invented here.

## 1. Inventory reconciliation [M — counted this task]
Generated ring (`pnr/pad_plan.json` → `rtl/chip_pads.v`, gf180mcu_ocd_io):
- **89 ring slots**: 52 bi_t outputs, 11 inputs (6 in_c + 5 in_s),
  6 asig_3p3 analog sense, 4× DVDD + 4× DVSS, 4× VDD + 4× VSS,
  AVDD + AVSS, 2× brk5. Signal ports 69. Sides S/W/N/E = 18/18/25/28.
- `PAD_RESULTS.md` (5ag) states 80 slots, sides 15/16/23/26, 1× brk5,
  product depopulation 80→72. **Stale** vs generated RTL/JSON; treat
  RTL/JSON as record, doc needs correction in a future approved edit
  (not edited here — write scope is this directory only).
- Pad cell 75×350 µm, corner 355×355 µm, ring 350 µm deep/side [M LEF
  via PAD_RESULTS]. On 3.3×3.3 mm die: core window 2.6×2.6 mm, ring
  annulus ≈4.13 mm² [E arithmetic]. Leakage ~2 nW/pad tt [M liberty]
  ⇒ ring ≈0.18 µW [E arithmetic] — negligible vs AFE 4.77 mW [M].
- Control semantics characterised tt 3.3 V only [M]: CS Schmitt select
  (425 mV hyst) vs CMOS (18 mV); PDRV 1×/2×/3×/4× source
  3.21/6.43/9.64/12.86 mA @2.9 V, sink 5.17/10.34/15.51/20.69 mA
  @0.4 V; PU/PD ~12.5 µA; SL no measurable slew effect at 1×/10 pF.
  ss/ff, temperature, and load dependence: [U].
- Ring placed in an earlier PnR attempt (683 pad cells incl.
  corners/fillers [M PNR_RESULTS]); PDN hookup of DVDD/DVSS/VDD/VSS
  rails and EM/IR proof not done [M]; DRT not converged [M].

## 2. IO groups — electrical contract `[P]` (limits TBD where marked)
| Group | Pads [M] | Contract items to freeze |
|---|---|---|
| Analog sense V/I/In diff | 6 asig_3p3, south, AVDD/AVSS + brk5 isolation | Core nets dangle until AFE layout [M]; input range/common-mode vs sensor (CT/shunt decision [U], D-07), ESD diode leakage into sense node vs ND budget [U], guard/shield routing, test injection (doc 1 §3) |
| Clocks/reset | clk/mclk in_c, rtc_clk/rst_n in_s+PU | rtc crystal oscillator absent — external osc assumed, unconfirmed [M]; if crystal pins needed, pad type/count changes (floorplan). clk 10 MHz / mclk 13.1072 MHz [M chip_top]; jitter/level spec [U] board |
| UART | rxd in_s+PU, txd bi_t PDRV01 | Optical-port/comms-module levels, isolation board-level [U]; baud 9600–115200 [M fw] |
| SPI | sck/mosi/cs×4 PDRV01, miso in_c+PU | Boot owns CS0 until boot_done [M]; flash voltage/timing at 5 MHz boot SCK [M]; spare CS allocation (comms/tamper/SE?) vs doc 2 option D |
| LCD | 37 pads (32 SEG+4 COM+pol) PDRV00, N/E | **Bias levels absent**: ocd_io has no LCD bias generator; board resistors or custom analog block [M]. Digital bi_t drive of glass: DC-balance, voltage levels vs glass spec [U]. 37/69 signal pads = package driver [M] |
| Relay | zc/fb in_s, coil set/reset PDRV11 (4×) | Coil drive is gate-drive class [M]; external driver/coil current, flyback, welded-contact detect (fb) thresholds [U] board; safe state on boot_fail/reset [P] doc 2 |
| Status/test | cpu_fault PDRV00; 8 ADC-digital rev-A pads E | Product depopulate vs retain for DFT/analog test (doc 1) — decision changes ring slots 89→81 [E] and package |
| Power | DVDD/DVSS ×4 sides, VDD/VSS ×4, AVDD/AVSS ×1 | Count sized by symmetry/ESD return, not IR sim [M]; analog/digital rail join on-die vs package open [M]; POR/LDO/PSU interface NOT_STARTED [M backlog]; D-31 supply spectrum [U] |

## 3. ESD / latch-up contract `[P]`
- Every pad cell carries ESD diodes to DVDD/DVSS (analog to VDD/VSS)
  in extracted netlist; per-side power pads are clamp return [M].
  That is a topology statement, **not** an HBM/CDM/latch-up rating.
- Required evidence before any claim: foundry ESD qualification data
  for gf180mcu_ocd_io cells [X/U], clamp path resistance/inductance
  with final PDN, rail-break (brk5) domain crossing rules, analog-pad
  diode leakage/ capacitance vs AFE error budget, latch-up guard-ring/
  spacing rule compliance in final layout (KLayout/foundry deck A3),
  powered vs unpowered ESD paths, package-level CDM handling plan.
- Meter-level ESD/EMC/impulse/insulation is board/enclosure/sensor
  isolation territory (shunt vs CT undecided [M standards matrix]);
  chip pads alone support no meter-level claim. Levels TBD-licensed.
- Acceptance `[P]`: ESD/latch-up evidence table per pad group with
  source (foundry doc / sim / test) labelled; gaps listed, not
  waived silently. TLP/HBM testing only under approved budget (A7/A8).

## 4. Package / pinout contract `[P]`
- Bondable pins: 69 signal + power/break slots; how many power slots
  must bond vs can share package pins is [U] until PDN/EM-IR + package
  chosen. Product signal count 61 if 8 test pads depopulated [E],
  69 if retained. LCD reduction (smaller glass / COM-SEG sharing) is
  the only large pin lever [M chip_top]; it is a product decision,
  not an IO optimisation to assume.
- Package candidates, cost, thermal, moisture sensitivity, assembly
  capacity: all [U] (A7/A8). Die 3.3 mm + 89 slots [M] constrains
  body size/pitch — vendor quote needed, none invented here.
- Pinout freeze order `[P]`: sensor/isolation decision → analog pad
  placement (south strip) → LCD glass → test/DFT retention → power
  bonding → package. Reversing this order reopens floorplan.

## 5. Acceptance gates `[P]`
| Gate | Criterion | Status |
|---|---|---|
| Inventory truth | PAD_RESULTS reconciled to RTL/JSON (89 slots, 2× brk5) | Stale doc [M], fix pending approval |
| IO electrical | per-group V/I/timing table at tt/ss/ff + temp, loads stated | tt only [M]; rest [U] proposal E1 |
| Analog pad | leakage/cap vs ND/accuracy budget; AFE nets connected in layout | Dangling [M], budget [U] |
| ESD/latch-up | foundry qual data + clamp/PDN evidence per group | [U]/[X] |
| LCD bias | board vs on-chip decision + glass spec | Open [M] |
| Crystal | external osc vs on-chip RTC oscillator decision | Open [M] |
| Package | vendor pinout/cost/thermal quote vs 61/69-signal variants | [U] A7/A8 |

## 6. Dependencies
- **Floorplan**: ring depth fixes 2.6 mm core window on 3.3 mm die
  [E]; AFE south strip vs analog pads; eFuse/ROM macro placement
  (doc 2); DFT pad retention (doc 1); keepout renegotiation O7
  invalidates freeze candidate [M critical path].
- **Freeze**: pad list itself is outside chip_top RTL freeze candidate
  [E — chip_pads wraps chip_top], but crystal/LCD-bias/DFT choices
  that add RTL/analog blocks are freeze-visible. State which side of
  that line each decision falls on before A2 signing.
- **Analog**: D-27 level shifters drive phi/comp pad-vs-internal
  decision; D-31 supply spectrum sets decap/rail-join choice.
