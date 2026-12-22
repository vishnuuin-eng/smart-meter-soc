# MISSION003 slice C — real GF180 matched NMOS mirror layout + DRC/LVS/PEX

**Verdict: nominal Magic DRC 0, netgen LVS PASS (unique match, no property
errors), PEX extracted + post-layout ngspice run. All six negative mutations
D006–D011 detected by LVS. KLayout foundry-deck DRC BLOCKED (KLayout 0.28.16
"Heap lost" deck crash, not a clean result). No push, no installs, work only
in this directory.**

## Defect IDs D006–D011 — provenance honesty

No file on disk defines D006–D011 (searched mission DEFECT_REGISTER,
CURRENT_STATE, TASK_QUEUE, continuous-autonomous*). They are operationalised
as the six classes named in the task: missing contact / missing via /
floating dummy / broken guard / wrong net / short.

## Failing-first on MISSION002 primitives (`src/audit_old.py`, read-only)

`matched_pair_abba` (continuous-autonomous002-physical-adc): layers only
COMP/Contact/Metal1/Poly2/Pplus — **no Nplus implant, no Via1, no nets or
labels at all** (Rect = layer/coords/tag), abstract 2×10 µm Poly2 fingers on
one COMP stripe (no S/D separation, no device for LVS to recognise), dummy
"tie" is an unlabelled contact rect below the active stripe, guard ring has
no body net. Its own classification: DRC/LVS/PEX `NOT_RUN`, qualified=false.
⇒ all six defect classes are **undetectable** in the old model
(`results/old_primitive_audit.json`).

## Design (`src/gen_mirror.py` → Magic Tcl)

- Unit: real PCell `gf180mcu::nfet_03v3` W=10 µm L=2 µm (bandgap unit size,
  adc/bandgap.spice; slice B sizing in parallel — assumption: 100 µA-class
  mirror, 1:1). Sequence **D A B B A D**, pitch 6 µm; A (diode ref) and B
  (output) 2 units each ⇒ Wtot 20/2 µm per side. A unit centres
  x=7.95/25.95, B 13.95/19.95 ⇒ centroids coincident at 16.95 µm (ABBA).
- PCell provides pwell, ndiff+ndiffc, poly+polycontact, psub guard ring.
  Routing: metal1 terminal straps, via1 to metal2 stubs (cross guard strip),
  metal3 buses VSS/IOUT/IREF, via2 to buses. Dummy D/G/S and every
  guard/body tied to VSS. Pins IREF/IOUT/VSS on metal3.
- Two measured layout traps found and fixed during bring-up (retained as
  evidence in generator comments): (1) gate strap abutting D/S metal1 pads
  shorted D=G=S per unit (all terminals extracted VSS, DRC still 0);
  (2) `ext2spice lvs` mode suppresses caps in later extracts — PEX is
  extracted in a fresh Magic session. Also: PCell subcell must be saved or
  reload/flatten loses devices; stale .mag breaks gencell re-entry (pipeline
  cleans per-variant artifacts).
- Area: bbox −2.0..35.0 × −0.3..15.7 µm = **592 µm²** (incl. bus/pin
  overhang west; device field 34.5×12.1 µm).

## Results (actual runs, `bash src/run_all.sh`, ~11 s)

| Check | Result |
|---|---|
| Magic DRC (hier + flat) | **0 errors** both (`Total DRC errors found: 0` ×2) |
| netgen LVS vs `results/schematic.spice` | **PASS** — "Circuits match uniquely", no property errors; 6 devices W10/L2, A=IREF/IREF, B=IOUT/IREF, dummies all-VSS |
| KLayout GF180 foundry DRC deck | **BLOCKED** — deck crashes `Heap lost: DeepShapeStore` at rule V1.1 (KLayout 0.28.16, same failure class as CP002 logs); lyrdb total 0 is **not** a pass |
| PEX (Magic ext2spice, fresh session) | 6 devices + caps C(IREF,IOUT)=4.37 fF, C(IOUT,VSS)=5.96 fF, C(IREF,VSS)=12.90 fF; **cap-only, no extracted R** |
| Post-layout ngspice (tt, 27 °C) | IREF=100 µA ⇒ V(IREF)=**1.04273 V**; V(IOUT)=0.8 V ⇒ IOUT=**99.66 µA, ratio 0.9966**; schematic identical at DC (caps don't affect DC, no R-PEX — stated, not hidden) |
| Geometry readback | flat .mag layer rect counts + GDS (KLayout pya) layer/datatype counts, bbox exact −2/−0.3/35/15.7 µm (`results/summary.json`, `results/gds_readback.json`) |

## Negative-mutation detection matrix (each = one deliberate defect)

| ID | Mutation | Magic DRC | LVS | Detected |
|---|---|---|---|---|
| D006 | via1 contact omitted, A drain stub | 0 | FAIL | yes |
| D007 | via2 omitted, B drain stub | 0 | FAIL | yes |
| D008 | dummy D/G/S stubs omitted (floating) | 0 | FAIL | yes |
| D009 | all guard/body ties omitted | 0 | FAIL | yes |
| D010 | B drain via lands on IREF bus | 0 | FAIL | yes |
| D011 | metal3 bridge IOUT–VSS short | 0 | FAIL | yes |

Note: D006 first form (drain strap omitted) was **not** detected — PCell
end pads + stub still connected the drain; replaced with via1 omission and
recorded. DRC=0 on all mutations is expected: these are connectivity
defects, LVS is the detector — exactly what the old primitives lacked.

## Limits

Magic DRC ≠ foundry signoff (KLayout deck blocked above); PEX cap-only
(no strap R, so mirror ratio error from routing R is unmeasured); single
tt/27 °C sim point + DC sweep file; W/L is a documented assumption pending
slice B; dummy source area extraction merges into VSS node (as=35.2p on one
dummy, 0 on other — netgen still matches uniquely, property-clean).

## Files

- `src/gen_mirror.py` generator+schematic, `src/run_all.sh` pipeline,
  `src/audit_old.py`, `src/pex_sim.py`, `src/summarize.py`,
  `src/gds_readback.py`
- `results/nmos_mirror_abba.gds` (flat cell `nmos_mirror_abba_flat`),
  `.mag` hier+flat, `_lvs.spice`, `_pex.spice`, `_hier.spice`,
  `schematic.spice`, `nominal.lvs.log`, `nominal.magic.log`,
  `nominal.klayout.log/.lyrdb`, `summary.json/.txt`, `pex_sim.json`,
  `gds_readback.json`, `old_primitive_audit.json`, `model.json`
- `mutations/D006…D011/` per-variant GDS/mag/spice/LVS+Magic logs
- Replay: `bash src/run_all.sh`
