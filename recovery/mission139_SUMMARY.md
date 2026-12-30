# Mission139 summary — analog post-layout PVT/MC/noise
No push, production HOLD, analog NOT closed, 0 fully qualified.
All blocks simmed post-layout (BG/LDO M136, rest M134; lumped-cap
PEX [M+E], signoff RC/fill/EM-IR owed). 3 layout FAILs found:
LDO as-drawn `na` short (latch/no-start, since M130, LVS-blind),
BG vout clock injection ripple 3.30mVpp (bch ~19fF, dyn err
FAIL), LDO PSRRmin PEX 27.0-29.3dB cold/ss vs 30dB gate.
Passing: PGA PVT 9/9 + MC/fold 16/16, Int1/Int2/COMP, SNDR20
85.13-85.57dB [E] thin, BG noise/trim, POR/BIAS/CLK conditional
(flags: POR ss-40 assert 223mV, BIAS nb_cascn k2 1.82-2.52V,
CLK iref18 incompatible). Next: fix 3 FAILs + same-name audit,
rerun PEX suite. Report: mission139_postlayout/REPORT.md.
Staged local 121-139 unpushed.
