# Mission053 layout checkpoint — CONDITIONAL / production HOLD / local only, no push

Date: 2026-12-25 (overnight local-only). Bounded CPU: generator + verify + 4 ngspice decks.

## Input gap (honest)
- mission044/048/049/052 checkpoints were **not found on disk** (searched push-stage-smart,
  push-stage-aeic, tmp, goals, memory; MEMORY.md stops at Mission039). Block definitions were
  therefore reconstructed from MEMORY Missions 036–039 (FC-mid OTA, F3 density) + task names
  (OTA I_merge_GH aux, comparator, bandgap casc22, bias-gen unit-finger). **Assumed schematic** —
  sizing Wunit=4 µm/finger, L per row in `gen_layout.py`; I_merge_GH interpreted as two aux
  M3 trunks G/H merged by a bridge into `aux_gh`; casc22 = 22-unit cascode mirror rows.
  These assumptions must be replaced by the real 044–052 schematics before any closure claim.

## Layout generated (klayout.db, GF180MCU layers)
Unit-finger rows, ABBA interdigitation, dummy fingers both ends (gate tied to source rail),
guard ring (comp/nplus/M1 + contacts), nwell for PMOS rows, dualgate, M1 S/D/gate stubs,
M2 row rails, M3 inter-row stitch trunks per net, OTA aux G/H merge bridge.
Separate comp island per finger (no shared diffusion — area penalty, retained limit).

| Block | Size µm | Area µm² | Intended dev | Extracted dev (=intended+dummies) | Named nets |
|---|---|---|---|---|---|
| OTA_I_merge_GH | 67.5×107.1 | 7229 | 58 | 72 (+14 dummy) | 17, exact intended set |
| COMPARATOR | 39.5×80.3 | 3172 | 36 | 46 (+10) | 9, exact |
| BANDGAP_casc22 | 79.5×77.6 | 6169 | 92 | 102 (+10) | 13, exact |
| BIASGEN_unitfinger | 65.7×53.5 | 3515 | 40 | 46 (+6) | 15, exact |

Files: `mission053_all.gds` + per-block `.gds`, `*_nofill.svg` outline-only screenshots,
`intended_netlist.spice`, `layout_info.json`, `rects.json`.

## DRC
- **Foundry Ruby deck NOT_RUN**: KLayout 0.30.14 binary (`tools/klayout030`) fails to start —
  `libQt5Core.so.5` absent after VM reset. Not a foundry pass.
- DRC subset via klayout.db Region width/space checks (assumed GF180 rules: comp .22/.28,
  poly .18/.24, contact .22/.25, M1 .23/.23, via .26/.26, M2/M3 .28/.28): **0 violations all
  blocks** after fixing contact-over-poly shorts (L=1.0), dummy-via spacing, rail/dummy-rail
  collisions between rows. Enclosure/antenna/density-deck rules not checked.
- Density: COMP global 10.8–16.2%, 30 µm-window max 21.6–25.0% (≤70% GF180 global per
  Mission039); POLY global 3.8–6.7%, window max 9.2–12.8%. Low density = stitch-channel +
  island-per-finger overhead; not area-competitive vs F3 floorplan (14,938 µm² at real sizing —
  not comparable, Wunit assumed).

## LVS
- Netgen: **NOT_RUN** (no netgen binary on machine). Foundry KLayout LVS deck: NOT_RUN (Qt).
- KLayout LayoutToNetlist MOS3 extraction (bulk not extracted): device counts above match
  intended+dummies exactly; extracted named-net sets match intended sets exactly, no merged
  (shorted) nets after fixes. Dummies extract as extra devices tied to source — intended
  netlist excludes them, so formal LVS would flag them (known, disposition needed).
  Bulk/well connectivity, device W/L parameter compare: NOT_RUN.

## Cap-PEX (estimate, assumed coefficients)
Area densities M1 .05 / M2 .04 / M3 .03 fF/µm² + fringe .02 fF/µm. Totals:
OTA 301.9 fF, comparator 140.1 fF, bandgap 260.6 fF, bias-gen 168.5 fF.
No RC PEX, no coupling matrix — estimate only.

## Post-layout AC/DC subset (ngspice-42, GF180 typical, lumped PEX caps, CL=3 pF OTA)
- **OTA: FAIL retained.** DC out railed 3.24 V (fold 0.49 V, tail 0.48 V, Idd 34.5 µA);
  AC gain/UGB meas failed. Root cause: assumed schematic has no CMFB/diode-connected side
  and guessed bias voltages — bias/topology closure is schematic work, not layout. No gain/PM claim.
- Comparator DC: cmp_l 1.296 V / cmp_r 1.296 V, Idd 1.43 mA — **metastable in .op, FAIL**
  as DC evidence; transient regeneration NOT_RUN.
- Bias-gen DC: ib outputs 1.451 / 2.900 / 5.798 µA = 1:2:4 ratio within 0.1% (loaded 1.65 V),
  Idd 11.6 µA. PASS as subset only.
- Bandgap casc22 DC subset: bg_out 1.440 V into 10 kΩ, Idd 357 µA — mirror/cascode conduction
  only; BJT/resistor PTAT core, startup, TC: **NOT in layout slice, NOT_RUN**. No Vref claim.

## Retained FAILs / next slices
1. Real 044/048/049/052 schematics + sizing must replace assumptions; re-run.
2. Foundry DRC + LVS decks (restore Qt/KLayout binary or netgen) — currently NOT_RUN.
3. OTA bias/CMFB closure before AC/PM; comparator transient; bandgap core + startup.
4. Shared-diffusion fingers + stitch-channel compaction for area/density; RC PEX.
5. Dummy-device LVS disposition; bulk/well extraction.
Production HOLD. Nothing pushed.
