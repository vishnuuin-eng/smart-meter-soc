# Layout agent plan (per block, before drawing)
Owner direction 2026-12-28: remaining blocks odd; layout agents must
make a perfect plan for each block before drawing.
1. Sizing table: every device W/L/m, unit finger, area gate+cell.
2. Matching plan: CC/ABBA/interleave, centroid coincidence asserted,
   dummies (inner+outer), guard rings, well strategy, gradient axis.
3. Signal-flow floorplan: input->output left-to-right, quiet zone
   (passives/BJT/caps) away from clocks/digital edge, clock shielding.
4. Aspect ratio: target AR justified by tiling with neighbours;
   alternatives (square/wide/tall/L) compared, rejected with reason.
5. Density: COMP/POLY coverage + max window vs foundry max density
   checked BEFORE committing tight floorplan; fill plan.
6. Routing: spine/track count by interval colouring, channel widths,
   power trunk width/EM, pin escape side.
7. Verify: foundry DRC geometry 0, LVS vs augmented, PEX caps,
   post-layout sim; drawing no-fills shown before area claim.
Blocks: AUX, DAC const, DAC PTAT, NOTCHBUF (Mission119), then PGA,
Int1, Int2, COMP, LDO, POR/bias/clockgen bottom-up.
