# Pad ring / ESD design (milestone 5ag, 2026-12-19)

Pad ring designed and generated while the 5af imem-size decision is
pending -- and it changes that decision's maths: the ring forces a
larger die anyway (below).

## Library choice (measured from the PDK)

`gf180mcu_ocd_io`, not `gf180mcu_fd_io`: fd_io has no analog
VDD/VSS pad and no 3.3 V analog signal pad (only asig_5p0);
ocd_io has `vdd`/`vss` + `asig_3p3` and matches the OCD SRAM
macro family already in the floorplan. Every pad cell is
75 x 350 um, corner 355 x 355 um (LEF), so the ring is 350 um
deep on all four sides. Leakage ~2 nW/pad (liberty tt 3.3 V).

## Control semantics measured by transistor sim

CS/PDRV/SL/PU/PD are undocumented in the open PDK, so they were
characterised with ngspice on the extracted pad subcircuits
(`pnr/run_pad_sims.py`, tt 3.3 V):

- bi_t CS=0: CMOS input, Vth 1.097/1.079 V (18 mV hyst) -- same
  as in_c. CS=1: Schmitt, 1.350/0.925 V (425 mV hyst) -- same
  as in_s. So CS selects the input buffer type.
- PDRV 00/01/10/11 = 1x/2x/3x/4x drive: source @2.9 V =
  3.21/6.43/9.64/12.86 mA, sink @0.4 V = 5.17/10.34/15.51/
  20.69 mA.
- PU/PD ~12.5 uA at mid-rail (~130 kohm equivalent).
- SL: no measurable slew change at 1x into 10 pF (5.4 vs 5.5 ns
  10-90%); tied to 1 (slow) anyway for EMI, costless.

Pin configuration from these numbers: clocks/bitstreams in_c;
rst_n/uart_rxd/relay_zc/relay_fb/rtc_clk in_s (Schmitt, PU where
the line can float); LCD/ADC-timing/cpu_fault bi_t PDRV=00;
UART/SPI PDRV=01; relay coil gate drive PDRV=11. All outputs
OE=1, IE=0, SL=1.

## Ring plan (`pnr/pad_plan.py` -> `rtl/chip_pads.v`, `pad_plan.json`)

80 ring slots + 4 corners: 52 bi_t outputs, 11 inputs, 6 asig_3p3
analog sense (V/I/I-neutral differential pairs), 4x DVDD + 4x
DVSS (one pair per side), AVDD + AVSS, 1x brk5 rail break
between the analog and digital sections on the south side.
Sides: S=15 (analog + clocks/reset, quiet side), W=16 (comms +
relay), N=23 (LCD seg[0..15] + COM/POL), E=26 (LCD seg[16..31]
+ 8 ADC-digital rev-A test pads). Product depopulates the ADC
test pads: 80 -> 72 slots. LCD is 37 of the pads -- still the
pin-count driver if a smaller package is ever targeted.

ESD: every pad cell carries ESD diodes to DVDD/DVSS (analog
pads to VDD/VSS) in the extracted netlist; the per-side power
pads are the clamp return. HBM/CDM levels are a foundry
qualification item, not claimed here. The brk5 separates the
analog rail segment so modulator switching current does not
share the digital ESD/return path on the south side; whether
the analog and digital rails join on-die or only at the package
is a layout decision still open.

## Die-size consequence (PPA -- feeds the 5af decision)

Ring depth 350 um/side. Core occupancy uses logic 0.835 mm2
(5ac) + SRAM 1.865 mm2 + AFE est. 0.33 mm2 (3 modulator
channels + shared bandgap):

| die | area | side cap | core | occ +AFE | occ +AFE+16K imem |
|---|---|---|---|---|---|
| 2.6x2.6 | 6.76 mm2 | 25 (E side needs 26: no fit) | 1.9 mm | 84% | 118% |
| 2.9x2.9 | 8.41 mm2 | 29 | 2.2 mm | 63% | 88% |
| 3.1x3.1 | 9.61 mm2 | 31 | 2.4 mm | 53% | 74% |
| 3.3x3.3 | 10.89 mm2 | 34 | 2.6 mm | 45% | 63% |

The current 2.6x2.6 mm die cannot take the ring at all (east
side overflow + 84% core occupancy). Keeping today's 2.4 mm
core means a 3.1x3.1 mm die (+42% silicon vs 2.6). Note the
interaction with 5af: at 3.1 mm the 16 KB imem option still
lands at 74% occupancy (DRT-hard, cf. the 5ab-5ac congestion at
~47-56%); 16 KB imem realistically pairs with the 3.3 mm die
(63%). Conversely a 2.9 mm die (63% with AFE, 8 KB imem) is the
smallest credible product die and makes DRT harder than today.
This trade -- die cost vs imem headroom vs DRT risk -- is the
decision now needed from Vishnuu, superseding the 5af framing
which assumed the 2.6 mm die survived.

## Verification / limits

- `chip_pads.v` elaborates in yosys against the ocd_io blackbox
  models + full chip_top hierarchy (84 pad instances, hierarchy
  check clean). No PnR run with pads yet: LibreLane pad
  placement + PDN hookup of DVDD/DVSS/VDD/VSS rails is the next
  physical step, gated on the die-size decision.
- Analog sense core nets (av_*) are dangling until the AFE is
  laid out; crystal oscillator circuit for rtc_clk is not in
  the pad (external oscillator assumed -- confirm).
- LCD bias levels: still external (5t left them to the pad
  ring; the ocd_io library has no LCD bias generator, so bias
  resistors/levels are board-level or a custom analog block --
  open item, now explicitly board-level unless designed).
- Power-pad count (4+4 digital, 1+1 analog) is sized by
  symmetry/ESD return, not by an IR-drop sim; EM/IR (PSM)
  remains queued after DRT convergence + macro PDN proof.

Next: die-size + imem decision (above), then pad-ring PnR
config, DRT convergence, post-route STA/DRC/LVS, EM/IR+DFM,
DLMS association/security.
