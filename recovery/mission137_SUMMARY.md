# Mission137 summary — full-chip floorplan fit
No push, production HOLD, AFE not closed, 0 fully qualified.
Full chip fits geometrically on 3.3x3.3mm die / 2.54mm core,
0 overlaps asserted: B137 analog (channels|middle LDO/CLK/POR/
BIAS|BG right, M136 sizes) 2346.1x810um=1.900mm2 fill79.1%;
SRAM12 (301.3x515.81 LEF) 6x2 north-west 1.865mm2; logic
north+east free 2.062mm2 after eFuse reserve; pads89
(S18/W18/N25/E28) not limiting, east slack490um. Binding risk
is logic density 50.3% (45.3% with conditional spill; logic
1.037mm2 [U] sensitivity 43-58%) vs 42% where DRT already
struggled — routing unproven, next test LibreLane placement+
GRT with analog obstruction. Die 3.1 fails analog width/density,
3.4 trend ~36% density owner cost call. Gaps: no LDO cap pads
in pad plan, eFuse 5V unqualified, assembly GDS/PDN/thermal/
VREF/CLK coupling owed. Report: mission137_full_chip/REPORT.md.
Staged local only (121-137 unpushed).
