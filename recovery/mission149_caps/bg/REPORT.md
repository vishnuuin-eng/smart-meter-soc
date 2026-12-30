# Mission149 slice A — BG x2 capacitor audit (value, metal, MIM vs MOS vs MOM)
2026-12-30 GF180MCU 5LM MIM-B, production HOLD, NO design change,
BG x2 unchanged (owner decision M148), no push.
[M]=measured (sim/layout/PDK model), [E]=estimate/arithmetic, [U]=unproven.
Base: M112 schematic (bg111_r2s15 + bg109 DACs + ref_buf104, dyn112 decks),
M121 5LM redraw, M136 repack 713,763um2, M139/140 post-layout, M148 area.
Per-cap table: `bg_caps.csv`. Sensitivity: `sens_tt27.csv`, `scripts/run_sens.py`.
MOS C-V: `mos_cv.csv`.

## Plain verdict
- BG x2 has **13 cap groups, 31 physical caps, 230.6pF total,
  115,318um2 plate = 16.2% of the 713,763um2 bbox** [M arithmetic].
  CORE and PTAT DAC have **zero** caps. Biggest: Cnt1+Cnt2
  4x20pF = 40,000um2 plate (34.7% of all plate, 5.6% bbox),
  then Cs 6x5pF 15,000, Chold/Cdec/Cq/Chold2 10,000 each.
- **Every cap is the same device**: MIM-B `cap_mim_2f0`, **2.0fF/um2,
  bottom plate M4, top plate FUSETOP+M5, VIA4 sea, noshield model**
  (`cap_mim_2f0_m4m5_noshield`; schematic src still names the pre-M121
  `m3m4_noshield` variant, same density/value). No MOS cap, no MOM cap
  is drawn anywhere in BG.
- Only Cnt, Cs/Chold, Cgp, Cnb were ever swept. Cvref/Cpg/Cst/Cdec/
  Cq/Chold2 are inherited round numbers (20/10/7/3pF) with no
  recorded sweep — that is where the audit risk/oversize sits.
- Halving the big SC groups is **not free**: measured mean vout
  shifts of order 0.3mV (trim headroom is only 0.110mV) and ripple
  steps x~2 on the held node. Plate saving also does **not** convert
  1:1 to bbox: AUX cap shrink = ~0 bbox in the M136 floorplan
  (top row set by PTAT-rot height, width by CONST|NOTCH|CONST row);
  NOTCH cap shrink converts only if NOTCH width actually shrinks
  (M136 estimate: notch halve plate -27.5k, bbox -20..40k [E]).
- MOS caps exist in the PDK at ~2x MIM density in strong inversion
  but are strongly nonlinear at BG node voltages and their model has
  **zero leakage by construction** — no electrically-safe MOS saving
  is proven for any precision node. MOM has no PDK device/model/LVS
  extraction and lower estimated density than MIM. Details §4-5.
- Recommendation: keep all MIM, keep values. If area must fall,
  the only testable lever is ratio-preserving NOTCH SC shrink
  (Cs+Chold and/or Cq+Chold2 together) + trim-target refreeze +
  PVT/MC/dynamic requal, worth ~17.5k plate / up to ~20-40k bbox [E]
  combined with Cnt 20->10pF plate -20k (bbox ~0 unless repack).
  Cnb/Cgp/Chold2/Cout must not shrink (evidence below).

## 1. Inventory [M]
| group | block | count | pF ea | plate um2 total | % plate |
|---|---|---:|---:|---:|---:|
| Cnt1+Cnt2 | AUX x2 | 4 | 20 | 40,000 | 34.7 |
| CsA1-3+CsB1-3 | NOTCH shared | 6 | 5 | 15,000 | 13.0 |
| Chold | NOTCH | 1 | 20 | 10,000 | 8.7 |
| Cdec | NOTCH (6 units over MOS) | 1 | 20.004 | 10,002 | 8.7 |
| Cq1+Cq2 | NOTCH | 2 | 10 | 10,000 | 8.7 |
| Chold2 | NOTCH | 1 | 20 | 10,000 | 8.7 |
| Cgp | CONST DAC x2 | 2 | 8 | 8,000 | 6.9 |
| Cvref | AUX x2 | 2 | 7 | 7,000 | 6.1 |
| Cpg | AUX x2 | 2 | 3 | 3,000 | 2.6 |
| Cnb | AUX x2 | 2 | 1 | 1,000 | 0.9 |
| Cout140 | top (M140) | 1 | 2.032 | 1,016 | 0.9 |
| Cst | AUX x2 | 2 | 0.25 | 250 | 0.2 |
| Cmil | CONST DAC x2 | 2 | 0.05 | 50 | 0.0 |
| **total** | | **31** | | **115,318** | 100 |
Schematic = layout values exactly (M112 dyn deck ideal caps =
M121 extracted = M140 augmented), except: Cdec drawn 20.004pF
(6x100x16.67 units, perimeter), Cout140 +2.032pF added M140
(not in M112), and 1fF `CvrefA/B 0.001p` convergence caps in the
dyn deck are testbench-only, not drawn. DAC src comment
"compensation cap gp-vdd 2pF" is stale — cgplen=160u gives 8pF [M].

## 2. Metals: which metal, top/bottom, shield [M M121/M140]
All caps: **bottom M4** (plate+0.6um enclosure, CAPMK), **top
FUSETOP+M5**, VIA4 sea in top plate, bottom connects only via VIA4
outside FUSETOP (MIMTM.1/.5/.10, DRC geometry 0 M121/M136/M140).
Model variant is **noshield** — PDK offers only `*_noshield` MIM
models (m2m3/m3m4/m4m5/m5m6 by metal option); there is no shielded
MIM device to pick. Shielding is by plate assignment instead:
- Signal on **top (M5)**, quiet rail on **bottom (M4)**: Cnt/Cvref/
  Cnb/Cst (bot vss), Cpg (bot vdd), Cs/Chold/Cdec/Cq/Chold2/Cout
  (bot vss). Bottom plate shields signal from substrate/MOS below;
  Cdec's M4 vss plate is explicitly the shield over the buffer MOS
  rows it sits on. This is the correct orientation.
- Exceptions, signal on **bottom**: Cgp (top vdd, bot gpcap) and
  Cmil (top vr, bot gp). Bottom plate has the larger parasitic to
  substrate/lower metal, so gpcap/gp carry extra parasitic [E];
  swapping would put vdd/vr on bottom — vr is also sensitive, so
  Cmil has no clean orientation; Cgp could swap (vdd bottom =
  shield) at redraw, saving nothing, PM requal owed. Flag only.
- Lower-metal MIM (M3/M4 as pre-M121, or M2/M3): same 2fF/um2,
  **zero area saving**, and it was the M120 stack conflict that
  forced the M121 M4/M5 redraw in the 5LM stack. Do not revisit.
- Stacked MIM (two MIM levels in parallel): 5LM MIM-B provides one
  MIM level (M4/M5). A second level means 6LM option-B stack
  change for the whole chip — cost/DRC/routing impact far beyond
  BG, not a BG-local lever [E]. Parallel MOS-under-MIM is §5.
- Density fill: cap plates are why M4/M5 coverage is ~50/48% in
  AUX/NOTCH while M3 fell to ~4.8% (M121); shrinking caps worsens
  M4/M5 density and fill must be regenerated after routing
  (owner sequence rule). 100x100 plates sit at MIMTM.8b limit,
  no dummy cap ring (retained M121).

## 3. Per-cap purpose / sizing / evidence / verdict
Full table in `bg_caps.csv` (purpose, equation, margin, min
plausible, saving, risk). Summary by class:
- **Swept, correctly sized — do not shrink:** Cgp 8pF (2pF limit
  cycle PM 9-11deg, 8pF phase -89deg, 16pF PM16 only [M094];
  zero at 201kHz with Rz99k); Cnb 1pF (0.5/1/2pF ss-40 nb peak
  +28.8/+3.4/+2.3mV [M092], and post-layout ss-40 nb already
  63.7mV vs 50mV POR42 scale [M139] — undersized at that corner
  if anything); Chold2 20pF (load-bearing vs clock coupling:
  1.087fF residual steps it ~160uV [M140], halving doubles step);
  Cout140 (free gap, defence-in-depth, removing saves 0 bbox).
- **Swept coarse, possibly oversized:** Cnt 20pF (M101: 0pF nt
  95-139mVpp, 20pF nt 2.2-2.3mVpp/vref 76uVpp best, 100pF worse
  rmsdev; 5/10pF never tried — the gap in the sweep);
  Cs 5pF/Chold 20pF (M102: Cs1/2/5 + Ch10/20/47 screened,
  Cs5/Ch20 chosen 27uVpp; ratio alpha=0.429 is the design
  variable, absolute size sets injection/kT-C/droop).
- **Inherited round numbers, no sweep found [U]:** Cvref 7pF,
  Cpg 3pF, Cst 0.25pF, Cdec 20pF, Cq 10pF, Chold2 20pF (value),
  Cmil 50fF. Cdec is simultaneously oversized for chop-spike
  shunting and **undersized for ADC charge dump** (0.65pC/cycle
  -> 36mVpp spike, M102 retained) — shrinking it trades the wrong
  way until the ADC dump load is frozen.
- Margins the caps sit inside [M]: trim dynamic worst 1.714mV vs
  1.824mV gate (110uV headroom, M112); ripple sch 78-113uVpp,
  post-layout 220-270uVpp vs <200uVpp target not met (M140);
  noise total eff 27.2uV vs 38.9uV ceiling, SNDR ~85.7 vs 85dB
  (M139/148) — kT/C of SC caps (notch ~1.7uV, post-notch 4.02uV
  in 500Hz [E104]) is **not** the binding term; injection, mean
  shift and droop are. PVT/MC: caps are DC-open, static trim MC
  128/128 unaffected by cap value [M112/139]; dynamic shift
  spread over mismatch MC is unmeasured [U112] for any cap change.

## 4. Sensitivity sims run here [M149]
Method: M112 x2 dyn deck tt27, one group scaled, 12 cycles,
mean last-4 / pp last-cycle (M140 method). Anchor: 24-cycle base
rerun vout 1.216407V/101.8uVpp = M112/M140 sch 1.216409/101.9 [M].
12-cycle base mean is 80uV low (IIR settle) — compare variants
only against 12-cycle base. Results in `sens_tt27.csv`:
| variant | dvout mean uV | vout pp uV | vnotch pp uV | vbuf pp uV | nt1/nt2 pp mV |
|---|---:|---:|---:|---:|---:|
| base | 0 (1.216327V) | 103.4 | 1159 | 3773 | 1.89/2.07 |
| Cnt x0.5 (10pF) | +3 | 103.4 | 1159 | 3773 | 3.12/4.02 |
| Cnt x0.25 (5pF) | +2 | 103.4 | 1159 | 3773 | 4.90/6.70 |
| Cs x0.5 | +63 | 147.6 | 1159 | 3768 | - |
| Cs+Chold x0.5 | +272 | 105.0 | 2190 | 3830 | - |
| Chold x0.5 | +52 | 99.5 | 2190 | 3836 | - |
| Cdec x0.5 | 0 | 103.4 | 1265 | 6852 | - |
| Cdec x0.25 | 0 | 103.4 | 1484 | 11878 | - |
| Cq x0.5 | -299 | 185.6 | 1159 | 3773 | - |
| Chold2 x0.5 | +69 | 200.3 | 1159 | 3773 | - |
| Chold2 x0.25 | +90 | 408.2 | 1159 | 3773 | - |
| Cq+Chold2 x0.5 | +76 | 198.9 | 1159 | 3773 | - |
Idd 257.2uA unchanged all variants [M].
Interpretation: - **Cnt is oversized for vout**: even 5pF leaves vout mean/ripple
  unchanged (+2uV/103.4uVpp); cost is internal nt ripple
  1.89/2.07 -> 4.90/6.70mVpp and vrefA ripple +9% (4959->5412uVpp).
  Whether nt disturbance hurts flicker/offset retention is [U] —
  that, not vout, gates Cnt 20->10pF (plate -20,000).
- **Cdec is oversized for vout**: x0.25 vout unchanged, but vbuf
  chop spike 3.77 -> 11.88mVpp. Buffer internal swing/ADC dump,
  not vout ripple, gates it. Plate is over MOS rows anyway.
- **SC hold caps are load-bearing**: Chold2 x0.5 ripple
  103->200uVpp, x0.25 ->408uVpp (on top of post-layout
  220-270uVpp residual this fails the <200 target outright);
  Cq x0.5 mean -299uV/186uVpp; ratio-preserving Cq+Chold2 x0.5
  +76uV/199uVpp — mean acceptable only with trim refreeze,
  ripple doubles. Cs+Chold x0.5 keeps ripple (105uVpp) but mean
  +272uV and vnotch step x1.9; Chold x0.5 alone +52uV/99.5uVpp
  is the gentlest NOTCH lever. Cs x0.5 alone +63uV/148uVpp.
Not run [U]: PVT/ss105 variants, mismatch MC, tran-noise,
startup with scaled caps, PEX coupling with smaller Chold2/Cout.
A tt27 mean shift can be re-centred by refreezing the 1.21555V
trim target, but shift spread vs PVT/MC is what eats the 110uV
headroom and is unmeasured for every variant.

## 5. MIM vs MOS vs MOM [M PDK + M149 C-V sim, E otherwise]
PDK devices available (libs.tech/ngspice + klayout LVS decks):
MIM 1.0/1.5/2.0fF/um2 (2.0 used, <=6V); MOS inversion
`cap_nmos/pmos_03v3` + `_b` well variants + 06v0; **no MOM device,
no MOM model, no MOM LVS extraction** (metal fringe exists only as
PEX parasitic).
| | MIM 2f0 (current) | MOS 3.3V inv. | MOS _b (well) | MOM custom |
|---|---|---|---|---|
| density | 2.00 fF/um2 flat [M] | 3.98 max, 0.02-2.92 at BG biases [M] | 3.99 max, 1.14-3.97 [M] | ~0.2-0.35/layer, ~0.8-1.4 stacked 4L [E] |
| linearity/VCC | vcr1 8.7ppm/V, vcr2 9.2ppm/V2 (model, commented out in deck) | tanh C-V: NMOS 0.67fF/um2 @0.5V, 2.92 @0.71, 3.98 @1.216 [M] | gradual: 3.24 @0V, 3.97 @1.216 (n_b) [M] | linear (metal) [E] |
| leakage | gleak model: 23fA per 20pF @1.216V [M] | **model = 0 exactly; real gate+junction leak unmodelled [U]** | same [U] | none (metal) [E] |
| matching | plate-area, Cs 1% mismatch ~no ripple change [M102] | Vt/oxide driven, C-V slope amplifies mismatch at mid-bias [E] | same [E] | geometry/fringe, uncharacterised [U] |
| tempco | tc1 +14.6ppm/K, tc2 -0.056ppm/K2 [M model] | no tc in model [U] | no tc [U] | ~metal/dielectric, small [E] |
| parasitic | bottom-plate to substrate; signal-on-top shields | well/substrate is one terminal: substrate noise + junction cap + well resistance (ESR) | well terminal, DNWELL area | large fringe to neighbours/substrate, eats routing layers |
| voltage | <=6V | 3.3V oxide, bias must stay in inversion | 3.3V | metal spacing rules |
| DRC/LVS/model | full: DRC geom0 + LVS match M121/140 | LVS extraction exists (4.4fF/um2 nominal, MOS_CAP_MK); DRC = MOS rules + well/tap/guard overhead | same | **none: drawn as routing, extracted only as parasitic, value unproven** |
MOS C-V measured here (100x100um, AC 1kHz, `mos_cv.csv`):
NMOS density 2.918 @0.71V (nt nodes), 3.980 @1.216V (vref/vout),
0.674 @0.5V, 0.025 @0V; PMOS 3.437 @-0.94V (pg-vdd), 1.092
@-0.71V, 3.939 @-1.216V; n_b 3.879 @0.71V, 3.966 @1.216V.
Corner scaling in model is only +/-10% (moscap_ff/ss) with no
tempco, no leakage, no mismatch — model support is thin [M].
Per-cap type mapping (saving counted only if electrically safe):
- **Keep MIM, MOS/MOM unsafe:** Cnt (0.71V mid-C-V slope, leakage
  into 5.5uA servo nodes), Cvref (leakage x R2 94k: 1nA = 94uV
  vref error [E]), Cs/Cq/Chold/Chold2 (sample accuracy, droop on
  passive hold nodes, C-V during share transient), Cgp/Cmil
  (comp accuracy), Cnb (startup margin), Cout (passive vout droop).
- **MOS candidate, saving unproven [U]:** Cdec (vbuf 1.216V,
  NMOS density 3.98 -> plate ~5,000 vs 10,002, but footprint is
  over MOS rows already so bbox saving ~0, and leakage loads the
  1uA-class buffer through Riso 3k: 1uA leak = 3mV [E]);
  Cpg (PMOS 3.44fF/um2 -> ~1,750 vs 3,000/side, leakage into pg
  mirror gate unquantified); Cst (trivial 250um2 total).
  MOS-under-MIM parallel stacking (FEOL MOS + M4/M5 MIM same
  footprint, ~5.9fF/um2 combined [E]) is the only density lever
  with real upside, and only for decap-class nodes (Cdec/Cpg)
  after leakage + well-noise + LVS/PEX proof. **Proven safe
  saving today: 0um2.**
- **MOM: reject for BG.** Estimated stacked density below MIM,
  consumes M1-M4 routing in blocks whose routing already failed
  to converge at top level (M143-147), no model/LVS/DRC device,
  coupling to clock/vref routes is exactly the M139 failure mode.
  Custom MOM would need PEX-calibrated extraction + silicon or
  foundry data before any value claim [U].

## 6. Minimum plausible + saving roll-up [E, gated on requal]
| lever | plate saving | bbox saving | gate |
|---|---:|---:|---|
| Cnt 20->10pF x4 | 20,000 | ~0 (repack needed) | tran ripple/mean PVT + noise retention |
| Cs+Chold halve (ratio kept) | 12,500 | part of NOTCH 20-40k | mean-shift refreeze + PVT/MC + droop |
| Cq+Chold2 halve (ratio kept) | 10,000 | part of NOTCH 20-40k | vout step/ripple vs 220-270uVpp residual |
| Cvref/Cpg/Cdec halve | 9,500 | ~0 | stability/ADC-dump freeze first |
| Cnb/Cgp/Cmil/Cst/Cout | 0 | 0 | do not shrink (evidence) |
Total testable plate ~52k (45% of plate, 7.3% bbox) but realistic
bbox ~20-40k (2.8-5.6%) and only via NOTCH width + repack [E].
This does not change the M148 conclusion: BG x2 stays; cap shrink
is a redraw-class requal, not a free area lever.

## Files / rerun
`bg_caps.csv`, `sens_tt27.csv`, `mos_cv.csv`, `scripts/run_sens.py`,
`decks/`, `logs/` (raw CSVs deleted, regenerable). Rerun:
`python3 scripts/run_sens.py tt27 <variant...>` from this dir.
Retained: all M112/139/140/148 limits (fnoicor query, dynamic MC,
ADC dump, clockgen, signoff RC/EM/IR, fill after routing,
0 fully qualified, production HOLD).
