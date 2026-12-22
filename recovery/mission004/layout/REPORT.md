# Mission004 layout — wide-swing cascode 1:4 (W40/L1.5 units, Vb diode W10/L1.5)

**Verdict: PASS (Magic DRC + netgen LVS + cap-PEX + post-layout ngspice).
Nominal Magic DRC 0 (hier + flat), LVS PASS (unique match, no property
errors), 45 devices. Post-layout (tt, 27 °C, Iref=Igen=100 µA,
Vout=1.65 V): IOUT=400.79 µA, err +0.196 % vs 400 µA, Rout=1081 kΩ
(±25 mV derivative) / 1071 kΩ (±250 mV secant), Vb=1.136 V,
Vov bottom/cascode 221/209 mV. All 5 mutations detected by LVS.
KLayout foundry-deck DRC BLOCKED (binary absent after VM restart — not a
pass). No push/ZIP; work only in `mission004/layout/`.**

Targets from `mission004/cascode_elec` WS_L1p5_W40 (prelayout err +0.20 %,
Rout 1068 kΩ secant / 1087 kΩ deriv, Vov 221/208 mV, |err|≤2 %,
Rout≥500 kΩ, Vov≤300 mV): all met post-layout at tt. Schematic and PEX
agree exactly at DC (cap-only PEX, no extracted R — stated, not hidden).

## Design (`src/gen_cascode.py`, reuses mission003/layout Magic flow)

- Finger = real PCell `gf180mcu::nfet_03v3` W10/L1.5; W40 unit = 4 fingers.
  BR (bottom ref) 4, BO (bottom out) 16, CR (cascode ref) 4,
  CO (cascode out) 16, GEN (Vb diode, W10/L1.5) 1, dummy 4 → 45 PCells.
  Ref = 1 unit, out = 4 units, both bottom and cascode.
- Single-row common-centroid, pitch 5 µm:
  `D D BO CO BR BO CO BO CO CR BO CO BO CO BR BO CO BO CO CR BO CO GEN`
  + mirror + `D D`. Mirror symmetry ⇒ every type centroid = index 22,
  x=111.7 µm (asserted in generator; indices in `results.json`).
  Bottom/cascode fingers interleaved in one row (same environment).
- Nets: BR D=MIDR G=TOP S=VSS; BO D=MIDO G=TOP S=VSS; CR D=TOP G=VB
  S=MIDR; CO D=OUT G=VB S=MIDO; GEN D=G=VB S=VSS; dummy/guard/body VSS.
  Pins TOP/OUT/VB/VSS on metal3; MIDR/MIDO internal labelled buses.
  Six metal3 buses (VSS/MIDR/MIDO/TOP/VB/OUT, y=13.0…19.0), metal2 stubs,
  m2c/m3c vias, metal1 straps — mission003 routing style.
- Bbox −2.0…225.0 × −0.3…19.3 µm = **4449 µm²** (flat-.mag and GDS
  readback agree). Gate area 615 µm²; single-row bus layout is
  matching-first, area-inefficient — honest cost, compact 2-row version
  not attempted.
- L=1.5 strap geometry measured, not assumed: PCell anchor is left-edge
  fixed, device centre = placement+1.70 µm at L1.5 (vs +1.95 at L2;
  polycontact 1.015…2.385). First run with the +0.25 µm shift shorted
  D–G through the gate metal piece at 0.96…1.015 (all nets extracted as
  VB, LVS fail); straps corrected to drain +0.70 / gate +1.70 /
  source +2.70 / guard +3.40 centres (`results/probe/`).

## Results (actual run, `bash src/run_all.sh`, ~13 s, `results/run_all.log`)

| Check | Result |
|---|---|
| Magic DRC (hier + flat) | **0 errors** both |
| netgen LVS vs golden schematic | **PASS** — "Circuits match uniquely", no property errors; 45× W10/L1.5 |
| GDS | `results/ws_cascode_1to4.gds` (flat cell), bbox −2…225 × −0.3…19.3 µm, readback `results/gds_readback.json` |
| KLayout GF180 foundry DRC deck | **BLOCKED** — klayout binary absent (apt layer wiped by VM restart); readback via pnr-venv `klayout.db` only |
| PEX (Magic ext2spice, fresh session) | 45 devices (kinds BR4/BO16/CR4/CO16/GEN1/D4 verified) + 13 caps, 318.5 fF total; largest MIDO–VSS 51.2 fF, TOP–VSS 45.1 fF, OUT–VSS 32.7 fF, VB–OUT 32.3 fF, MIDO–TOP 30.4 fF, MIDR–VSS 30.2 fF; **cap-only, no R** |
| Post-layout ngspice tt/27 °C | IOUT 400.785 µA (+0.196 %), Rout 1081 kΩ deriv / 1071 kΩ secant, Vtop 0.897 V, Vb 1.136 V, Vmidr 0.182 V, Vmido 0.183 V, Vov b/c 221/209 mV |

Environment note: Magic initially failed (`libGLU.so.1` missing, apt layer
wiped). Restored without installing: `libglu1-mesa` + `libopengl0` debs
extracted from the local apt cache into `tools_lib/`, used via
`LD_LIBRARY_PATH` in `src/run_all.sh` only. Nothing installed system-wide.

## Negative-mutation detection matrix (each = one deliberate defect)

| ID | Mutation | Magic DRC | LVS | Detected |
|---|---|---|---|---|
| X1 | m3c via omitted, first CO drain stub | 0 | FAIL (netlists do not match) | yes |
| X2 | first BO drain via lands on MIDR bus | 0 | FAIL (property errors) | yes |
| X3 | metal3 bridge OUT–VB short | 0 | FAIL | yes |
| X4 | dummy D/G/S stubs omitted (floating) | 0 | FAIL | yes |
| X5 | all guard/body ties omitted | 0 | FAIL | yes |

DRC=0 on mutations is expected: connectivity defects, LVS is the detector.

## Limits

Magic DRC ≠ foundry signoff (KLayout deck blocked); PEX cap-only (ratio
error from routing R unmeasured — err/Rout are device-λ only); single
tt/27 °C point, no post-layout PVT/MC; mid nodes are long buses
(MIDO–VSS 51 fF) so mid-node dynamics/settling not qualified; bottom
devices at Vds≈0.18 V (edge of saturation), Rout Vb-sensitive per
cascode_elec (Igen −25 % → Rout ≈516 kΩ prelayout); bbox area 4449 µm²
is not PPA-competitive vs a folded 2-row layout.

## Files

- `src/gen_cascode.py` generator+golden schematic (centroid assert),
  `src/pex_sim.py`, `src/summarize.py`, `src/gds_readback.py`,
  `src/run_all.sh` (replay: `bash src/run_all.sh`)
- `results/` GDS/mag/LVS+PEX spice/logs, `summary.json`, `pex_sim.json`,
  `gds_readback.json`, `model.json`, `schematic.spice`, `probe/`
- `mutations/X1…X5/` per-variant GDS/mag/spice/LVS+Magic logs
- `results.json` machine-readable summary (this directory)
- `tools_lib/` locally extracted libGLU/libOpenGL (runtime only)
