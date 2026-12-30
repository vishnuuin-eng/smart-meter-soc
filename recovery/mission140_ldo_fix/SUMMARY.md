# Mission140A summary — LDO fix (na short + PSRR)
No push, production HOLD, AFE not closed, 0 fully qualified.
na->na2 rename + same-name audit (PASS 140, FAILs M136 control);
fb/ga VSS-shielded spine, supplies far east; Cc 6->7.5pF,
Cfb 6->8pF (cap addition), Rz 100k->50k (sweep: cap-only
worst 27.9dB, chosen 32.3dB on 139 PEX). DRC geometry 0
(17 density), deep LVS match vs corrected augmented.
Fresh Magic PEX140: PSRRmin 9/9 PASS il5m, worst ss-40
31.07dB vs 30 gate (139: 27.00 FAIL), tt27 33.41, ss105
31.60; vout 2.4921-2.4928V, Iq 526-543uA, no peaking;
startup tt27/ss105/ff-40 starts il0.1/5m, OP no latch 9/9;
load-step ring <=17uVpp. Area 123,772um2 (+2,115, +1.74%
vs 121,657). Retained: fill, signoff RC, EM/IR, assembly,
Rz50k brownout/noise/MC/Cout-PM requal, inrush board limit,
AFE-rail freeze, audit other blocks, craft verdict.
Report: mission140_ldo_fix/REPORT.md. Drawing ~/workspace/ldo140_nofill.png.
