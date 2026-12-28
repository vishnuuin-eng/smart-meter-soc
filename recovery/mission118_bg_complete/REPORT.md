# Mission118 BG complete bottom-up layout (startup+chop+caps+DAC+buffer+notch)
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local.
Owner direction: bottom-up analog blocks one by one, floorplan from
real drawn sizes (Mission117 envelope floorplan superseded for BG).

Verdict: **all missing BG pieces drawn as real layout cells, each
geometry-DRC clean + LVS PASS vs augmented as-laid. Complete BG x2
placement from real sizes = 991.8x900.6um, 893,215um2 (0.893mm2),
block sum 772,746um2, fill 86.5%. This is 2.73x the Mission117 BG
allocation (327,590um2) — 117 BG envelopes were wrong, bottom-up
caught it. AFE NOT closed, 0 fully qualified, inter-block routing
NOT drawn, no integrated DRC/LVS/PEX claim.**

## 1. Drawn blocks [M, bbox from GDS]
| block | size um | AR | area um2 | xN | DRC geom | LVS |
|---|---|---|---|---|---|---|
| BG115 core (115) | 409.8x238.6 | 1.72 | 97,778 | 2 | clean* | PASS aug |
| BG118_AUX startup+chop+caps+mvbn+seed2+clamp | 280.8x255.2 | 1.10 | 71,660 | 2 | 0 | PASS |
| BG118_DAC_CONST | 258.9x386.7 | 0.67 | 100,137 | 2 | 0 | PASS |
| BG118_DAC_PTAT | 240.8x179.1 | 1.34 | 43,135 | 2 | 0 | PASS |
| BG118_NOTCHBUF SC notch+chop2 buffer+post SC | 447.8x329.0 | 1.36 | 147,326 | 1 | 0 | PASS |
*115: geometry clean, density-only, fill variant DRC PASS 0.
118 cells: density/fill violations only (aux 11, const 13, ptat 7,
notchbuf 9), no fill drawn. Aux Magic DRC 0.
Per-core total (core+aux+const+ptat) = 312,710um2; x2 + notchbuf
block sum = 772,746um2.

Sizing/matching highlights: aux chop TG mirrored, Cnt1/2 100x100
20pF MIM exact, seed resistors serpentine dummies; const DAC
segment unit W12 folded CC (k4-k7 centroids coincident asserted),
Rref L4514 serpentine, att/dump ABBA; PTAT segment unit W16.4
folded CC; notchbuf input pair ABBA 12+12, Cs checkerboard,
W20 unit buffer. Details: aux/REPORT_AUX.md, dac/REPORT_DAC.md,
notchbuf/REPORT_NOTCHBUF.md.

## 2. Placement (floorplan from real sizes)
A flank left, B flank mirrored right, cores+notch centre column,
10um gaps: bottom constA|notchbuf|constB, mid auxA|coreA|auxB,
top ptatA|coreB|ptatB. 991.8x900.6um AR1.10, fill 86.5%.
GDS bg118_complete_x2_placement.gds (instances+labels only),
drawings bg118_floorplan_outline.png (outline, no fills) and
bg118_complete_nofill.png (actual shapes, outline only).
Inter-block routing, pin escape, power grid NOT drawn — placement
area is a lower bound; routing channels will grow it.

## 3. Floorplan consequence [M arithmetic]
- BG real placement 0.893mm2 vs 117 BG allocation 0.328mm2 (2.73x).
- vs 1.50mm2 AFE trial keepout: BG alone = 60% of keepout.
- 117 other blocks (3ch PGA/Int1/Int2/COMP 377k + LDO/POR/bias/
  clockgen 212.5k, still envelopes [E]) + BG 893k = 1.483mm2
  before routing reserve/decap/IF — 117 floorplan does NOT fit
  1.50mm2. Bottom-up drawing of remaining blocks decides true
  keepout; do not crush BG cells into 117 envelopes.
- Area drivers ranked: const DAC 100k/core (Rref serpentine band
  128um tall + Cgp 160x25 + spine/bands), notchbuf 147k (caps
  Cs30k+Ch10k+Cdec10k+Cq20k+Chold10k plate area), aux 72k/core
  (Cnt caps 20k plate), core 98k/core. Compaction levers for a
  later slice (not done, no spec change): DAC band/spine packing,
  Rref folding pitch, cap unit sharing under MOS, Cnt value
  re-check vs DEM ripple, x1-vs-x2 revisit only with noise MC.
  None assumed in this area.

## 4. Retained / decisions owed
1. **Metal stack conflict**: 118 caps M3/M4 MIM + ppolyf_u_3k
   verified 4LM/mim-B/poly_res=3k; core115 was variant D 5LM.
   Chip stack must be picked; 5LM => caps redraw M4/M5.
2. Bulk ties as-laid vs schematic (aux Xseedd, DAC NMOS cascodes,
   notchbuf cascodes bulk=vss, no DNWELL) — same class as 115
   SNC; body-effect recheck or DNWELL decision owed.
3. XCmil reshaped 12.5x2 (same 50fF) for via enclosure.
4. Ideal resistors drawn as poly equivalents: DAC Rz 99k=L33 3k,
   buffer Rpb/Rnb2 2.55M=L850 3k, Rnb 1.33M=L443, Riso 3k ppoly.
5. No fills, no PEX/post-layout sim of new cells, no EM/IR,
   trim register/level shifters/clockgen not drawn, Cnt plates
   single (no CC units/dummy ring), density closure at die level.
6. Power unchanged schematic x2 257uA tt27 [M112]; no post-layout
   power. SNDR/trim schematic evidence unchanged, not layout-qualified.

Next bottom-up one by one: PGA channel layout (then Int1/Int2/
COMP, LDO, POR/bias/clockgen), each real size, then full analog
floorplan + keepout re-price. BG inter-block routing + stack pick
before BG PEX sim with nothing external.
Rerun: README_RERUN.md. Probe: python3 probe118.py
