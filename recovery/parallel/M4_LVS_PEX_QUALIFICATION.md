# M4.1 LVS/PEX root cause + qualification plan (2026-12-20, audit only)

## Root cause: LVS was never actually run — there is nothing to compare

The first analog block (`adc/layout/`, SC integrator-1 cap array
Cs1=Cd1=2 pF, Cf1=4 pF, 5ax) is three unconnected PCell instances
placed side by side. Every element LVS needs is missing:

1. **No ports/labels.** `make_cap_array.tcl` only instantiates
   `gf180mcu::cap_mim_2p0fF` ×3 (31.6×31.6 µm, 31.6×31.6, 44.7×44.7),
   runs `drc check` (0 errors), writes GDS, extracts. No `label`,
   no `port`, no routing between caps, no common-centroid/dummy array.
2. **Extracted netlist is structurally empty at top level.**
   `cap_array_extracted.spice`: subckts `cap_mim_2p0fF_*` have **no
   port list**; top level is `Xcs1 cap_mim_2p0fF_2K88TD` etc. with
   **zero nodes** — the cap terminals exist only as floating internal
   nodes (`m4_n3280_n3160#`…). Netgen comparing this against any
   schematic would report unmatched/empty, which proves nothing.
3. **No schematic reference netlist** for the cap array exists in
   `adc/` (values are in prose: 5as/ANALOG_LAYOUT_FIRST_BLOCK.md).
   LVS needs a golden `.spice`/CDL with named ports and device model
   mapping (`cap_mim_2f0_m4m5_noshield`, c_width/c_length params).
4. **PEX not done and current extraction cannot support it:**
   `ext2spice lvs` mode was used (strips parasitics by design). The
   `.ext` file contains only coupling-cap lines (with duplicated
   entries) and substrate merges — no resistance extraction, no
   port-anchored nets, so no post-layout sim is possible.
5. Ratio error already known: Cf/Cs = 1.993 vs 2.000 (−0.35%); trim
   w 31.6→31.7 µm next iteration. DRC-clean ≠ LVS-clean ≠ matched.

This is a *completeness* blocker, not a tool failure. The digital flow
already proved Magic DRC + KLayout DRC + netgen LVS clear on a tiny
design (PNR_RESULTS 5z), so the toolchain path exists.

## Tool availability on this VM today (checked, not assumed)

| Tool | On PATH | Actual location / version | State |
|---|---|---|---|
| magic | no | `~/workspace/tools/magic/bin/magic`, 8.3.715 (per layout log; apt 8.3.105 cannot parse GF180 tech) | **BROKEN now:** fails to load `tclmagic.so: libGLU.so.1 missing` — VM restart wiped apt deps. Reinstall via `pnr/install_tools.sh` before any layout work. |
| netgen | no | `~/workspace/tools/pnr-venv/bin/netgen`, 1.5.336 | Works (batch banner verified). PDK setup: `~/workspace/pdk/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl` |
| klayout | no | python package in pnr-venv, 0.30.14 (docs said 0.30.9 — drift) | Present; DRC deck `libs.tech/klayout/tech/drc/gf180mcu.drc`. No standalone binary on PATH. |
| openroad/librelane | no | pnr-venv, 26.4.post5 / 3.0.17 | Works. |
| PDK | — | `~/workspace/pdk/gf180mcuD`, open_pdks 354ca965…, magic tech + device generators (`gf180mcuD-{fet,cap,res,bjt,dio,via}.tcl`) present | Present. |

Any script assuming bare `magic`/`netgen`/`klayout` on PATH will fail;
resume scripts already prepend the tool dirs — analog scripts must too.

## Qualification plan (primitives first, then blocks)

Primitives actually used in AFE schematics (`adc/*.spice`):
`nfet_03v3`, `pfet_03v3`, `ppolyf_u` / `ppolyf_u_1k`, `pnp_10p00x10p00`,
MIM cap `cap_mim_2p0fF`, plus metal/via stacks and substrate/well taps.
Qualify each with a minimal layout cell + golden schematic, positive
and negative tests, before OTA/integrator layout. Pass = netgen
"match" with device params within tolerance; negative tests must
*fail* LVS (a flow that passes everything proves nothing).

| Primitive | Positive test | Negative tests (must FAIL) | PEX check |
|---|---|---|---|
| nfet_03v3 / pfet_03v3 (single + multi-finger m/par as used, w=10u) | DRC 0, LVS match, W/L/m extracted = schematic | swap D/S where asymmetric, wrong m, missing bulk tie, gate shorted to S/D | Rds/gate R extracted; post-layout Id within agreed % of schematic at bias point |
| cap_mim_2p0fF (2 pF + 4 pF, with ports+routing) | LVS match, extracted C within 1% of 2.02/4.02 pF, ratio 2.000±0.1% after trim | swapped plates (if asymmetric/shield), missing dummy ring, shorted terminals | plate-to-substrate parasitic reported; coupling to neighbour quantified |
| ppolyf_u / _1k (bandgap lengths 114u–8000u, w=4u) | LVS match, R within tolerance, Kelvin taps if used | wrong length/width, missing end-cap/contact, substrate tie error | series R + parasitic C; TC not extractable — schematic model only |
| pnp_10p00x10p00 (×1 and ×8 array as in bandgap) | LVS match incl. collector/substrate net, emitter area ratio 8:1 | missing substrate connection, emitter short, wrong multiplicity | base/emitter resistance extracted if supported; else document gap |
| Via/metal stack M1–M5 + PDN strap geometry | LVS match on a strap test cell, antenna rules checked | missing via, enclosure violation (DRC must catch), open strap | via resistance chain vs hand calc |
| Well/substrate taps, guard rings | LVS match, no floating well (extraction warning = fail) | omitted tap, wrong well net (VDD/VSS swap) | — |

Block sequence after primitives pass: (1) cap array redo with ports,
routing, common-centroid + dummies → LVS + PEX + ratio re-measure;
(2) OTA (ota_fc_v3) layout → LVS/PEX → post-layout AC/offset vs
schematic (gain/GBW/settling deltas reported, Monte Carlo rerun on
extracted netlist for offset σ); (3) comparator + clock gen;
(4) bandgap+bias; (5) one full channel, then 3-channel AFE inside the
0.33 mm² south keepout; (6) top-level LVS vs chip_pads (analog ports
to pads, AVDD/AVSS isolation, brk breaks) — this is also the decisive
check for SRAM/PDN connectivity that PSM cannot prove.

Gates: no block is "layout done" without DRC 0 (Magic **and**
KLayout), netgen LVS match log preserved, PEX netlist + post-layout
sim delta table. Fix magic/libGLU and pin tool versions in
`install_tools.sh` first; record exact versions in every log header.
