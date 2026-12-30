# Mission144 summary — area hunt inside 3.3mm
No push, production HOLD, DRT not closed/rerun.
Need +0.269mm2 for density 0.50 (now 0.560).
Best levers: analog obstruction split +0.158, core inset E+N
+0.152 (high risk), BG wide-short +0.106 (redraw), eFuse shrink
+0.088 (rejected: bits), logic 5% cut, SRAM gaps +0.030-0.043,
A137 +0.041. Implemented split+fanout40: density 0.560->0.530
measured, but GRT congestion 0->274, wirelength +3.3% — void
locality cost. Combo split+A137+SRAMrow+fanout est 0.498.
Next: region-restrict void logic, then DRT A/B.
