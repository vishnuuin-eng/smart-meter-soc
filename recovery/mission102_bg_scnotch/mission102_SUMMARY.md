# Mission102 summary - BG on-chip SC notch+DEM, no external cap
Schematic only, NO push, production HOLD, layout gated, <=105C.
External 470pF eliminated: chosen Cs5/Ch20+dummy TG+buf_ota102
ripple 27uVpp/4.8uVrms tt27 (ext-cap best was 76uVpp), ss105
28uVpp, ff-40 30uVpp. Passive notch falsified (load droop),
buffer mandatory (+17.9uA, noise 26uVrms, offset +0.59mV tt).
Flicker unchanged ~136uVrms est total, NOT closed; budget freeze
+ foundry query still owner gates. Retained: ADC charge load
36mVpp spike, DC load >1uA drop, startup precharge owed, clock
gen owed, MC/tran-noise/layout owed. 0 fully qualified.
Report: mission102_bg_scnotch/REPORT.md
