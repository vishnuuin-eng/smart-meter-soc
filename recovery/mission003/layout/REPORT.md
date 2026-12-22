# MISSION003 slice C — GF180 matched NMOS mirror layout + DRC/LVS/PEX

## Correction (Wtot 20u → 60u): verdict

**Nominal Magic DRC 0 (hier + flat), netgen LVS PASS (unique match, no
property errors), PEX extracted, post-layout ngspice at IREF=100 µA /
V(IOUT)=1.65 V: Vgs=0.869 V, Vov=199.9 mV, IOUT=101.24 µA (+1.24%),
Rout=675 kΩ (derivative). All six mutations D006–D011 detected.
KLayout foundry-deck DRC still BLOCKED (0.28.16 "Heap lost" crash — not a
pass). No push, no installs, work only in this directory.**

Why: the Wtot=20u layout (2× W10/L2 per side) gave Vgs=1.043 V,
Vov≈373 mV at 100 µA, failing the electrical Vov target; slice B chose
W50/L2 (Vov=223 mV, err +1.13%, Rout=723 kΩ). This correction realises
≥W50 as a unit array: **6 units/side × W10/L2 = Wtot 60/2 µm, 1:1**.
W20 evidence preserved verbatim in `results_w20/` (incl.
`results_w20/REPORT_W20.md`); `results/` and `mutations/` are the W60 run.

### Electrical comparison (tt, 27 °C, IREF=100 µA, Vout=1.65 V unless noted)

| Design | Vgs (V) | Vth (V) | Vov (mV) | IOUT (µA) | Err | Rout |
|---|---|---|---|---|---|---|
| W20 layout (superseded; Vout was 0.8 V) | 1.043 | ~0.67 | ~373 | 99.66 @0.8 V | −0.34% @0.8 V | not measured |
| Slice B W50/L2 (single device) | 0.892 | 0.669 | 223 | 101.13 | +1.13% | 723 kΩ |
| **W60 layout PEX (this run)** | **0.869162** | **0.669248** | **199.91** | **101.243** | **+1.243%** | **674.79 kΩ deriv.** |

Honest read: W60 fixes Vov with margin (200 vs 223 mV at W50, ~373 mV at
W20), but err (+1.24% vs +1.13%) and Rout (675 vs 723 kΩ) are slightly
*worse* than slice-B W50 — expected λ/gds scaling at fixed L, not a layout
defect (schematic and PEX agree exactly at DC; PEX is cap-only, no R).
If err ≤1.13% / Rout ≥723 kΩ are hard targets rather than W50 reference
values, W60 does **not** meet them and an A5/B5 (W50) array is needed.
That was not attempted here: 5/5 cannot be common-centroid in one row
(index sums cannot match), so it needs a 2-row mirrored-stub/bus redesign
— not the "only if easy" case. Vov, the stated failing target, passes.

Rout method: central difference dVout/dIout over 1.64–1.66 V from a fine
DC sweep 1.55–1.75 V step 0.01 V (`results/pex_sim_dc.txt`,
`results/pex_sim.json`); cross-check 1/(Σ B-unit gds)=677.79 kΩ.
Vth from ngspice device OP (`@m.<dev>.m0[vth]`), Vov=Vgs−Vth — same
definition that reproduces slice B (0.8919−0.6692=222.7 mV).

## Design (`src/gen_mirror.py` → Magic Tcl)

- Unit: real PCell `gf180mcu::nfet_03v3` W=10 µm L=2 µm. Sequence
  **D A B B A A B B A A B B A D**, pitch 6 µm; A (diode ref) and B (output)
  6 units each, end dummies. Centroids verified in-generator (assert):
  A indices 1,4,5,8,9,12 and B indices 2,3,6,7,10,11 both mean index 6.5,
  centroid x=40.95 µm (unit centre = i·6+1.95 µm); dummies also 6.5.
- Routing unchanged in style from W20: metal1 terminal straps, via1 to
  metal2 stubs crossing the guard strip, metal3 buses VSS/IOUT/IREF
  (extended east to x=83 µm), via2 to buses. Dummy D/G/S and every
  guard/body tied to VSS. Pins IREF/IOUT/VSS on metal3.
- Golden schematic regenerated: XA1–6 IREF/IREF, XB1–6 IOUT/IREF,
  XD1–2 all-VSS (`results/schematic.spice`).
- Area: bbox −2.0..83.0 × −0.3..15.7 µm = **1360 µm²** (W20: 592 µm²),
  confirmed by flat-.mag readback and GDS readback (`results/summary.json`,
  `results/gds_readback.json`).

## Results (actual run, `bash src/run_all.sh`, ~17 s, log `results/run_all.log`)

| Check | Result |
|---|---|
| Magic DRC (hier + flat) | **0 errors** both |
| netgen LVS vs schematic | **PASS** — "Circuits match uniquely", no property errors; 14 devices W10/L2 (6 A, 6 B, 2 dummy) |
| KLayout GF180 foundry DRC deck | **BLOCKED** — "Heap lost" deck crash (KLayout 0.28.16); lyrdb total 0 is **not** a pass |
| PEX (Magic ext2spice, fresh session) | 14 devices + caps C(IREF,IOUT)=11.30 fF, C(IOUT,VSS)=15.63 fF, C(IREF,VSS)=37.44 fF; **cap-only, no extracted R** |
| Post-layout ngspice (tt, 27 °C) | table above; schematic identical at DC (caps don't affect DC, no R-PEX — stated, not hidden) |

## Negative-mutation detection matrix (each = one deliberate defect)

| ID | Mutation | Magic DRC | LVS | Detected |
|---|---|---|---|---|
| D006 | via1 contact omitted, first A drain stub | 0 | FAIL | yes |
| D007 | via2 omitted, first B drain stub | 0 | FAIL | yes |
| D008 | dummy D/G/S stubs omitted (floating) | 0 | FAIL | yes |
| D009 | all guard/body ties omitted | 0 | FAIL | yes |
| D010 | first B drain via lands on IREF bus | 0 | FAIL (property errors) | yes |
| D011 | metal3 bridge IOUT–VSS short | 0 | FAIL | yes |

DRC=0 on all mutations is expected: connectivity defects, LVS is the
detector. (D006–D011 provenance and the failing-first audit of the
MISSION002 abstract primitives are in `results_w20/REPORT_W20.md` and
`results/old_primitive_audit.json`, unchanged by this correction.)

## Limits

Magic DRC ≠ foundry signoff (KLayout deck blocked); PEX cap-only (mirror
ratio error from routing R unmeasured — err/Rout above are device-λ only);
single tt/27 °C point; dummy source-area extraction merges into the VSS
node (as=2.816p on one dummy, 0 on the other — netgen still matches
uniquely, property-clean, as at W20).

## Files

- `src/gen_mirror.py` generator+schematic (centroid assert),
  `src/pex_sim.py` (Vout=1.65 V, Vov, Rout derivative), `src/run_all.sh`,
  `src/audit_old.py`, `src/summarize.py`, `src/gds_readback.py`
- `results/` W60 GDS/mag/LVS+PEX spice/logs, `summary.json/.txt`,
  `pex_sim.json`, `gds_readback.json`, `model.json`, `run_all.log`
- `results_w20/` preserved W20 evidence + `REPORT_W20.md`
- `mutations/D006…D011/` per-variant W60 GDS/mag/spice/LVS+Magic logs
- Replay: `bash src/run_all.sh`
