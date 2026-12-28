# Mission113 summary
BG core heart drawn (mirror/cascode/DEM/PNP 1:8:1 CC/R1+R2 curvature
ppoly+pplus/NMOS mirror/servo/bias), x2 mirrored replication GDS.
KLayout foundry DRC geometry clean (12 density only), fill DRC PASS 0,
Magic DRC 0, LVS PASS vs augmented as-laid (72 dev), LVS FAIL vs
schematic subset (dummies + SNC bulk=vss retained). PEX C 634 caps
4512fF (trunk-dominated). Post-layout sim COLLAPSED retained
(vref 0.704V; schematic core alone 1.1904V/107.7uA tt27).
Area: bbox 343k um2/core uncompacted [M], row-cell sum 58.9k/core,
packed x2 ~140k + DAC/buffer/caps/startup => prior 145k total est
NOT supported, revised 175-190k [E]. Power 257uA x2 [M112].
Not drawn: startup/chop/caps/seed/clamp/DAC/buffer/notch. No push, HOLD.
Report mission113_bg_layout/REPORT.md
