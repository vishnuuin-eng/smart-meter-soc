# Mission109 DAC flicker lever - summary
2026-12-27 schematic only, NO push, production HOLD, layout gated.
Servo amp NOT culprit (0.24uV); att-mirror output sink 51uV + diode
25uV + standing 19uV dominate DAC 60.3uV group. Amp chop/enlarge
falsified (no change, gp ripple 7.4mVpp). Chosen: const DAC
att+stand WL3 (standw10.22) + PTAT att WL3/stand WL2 (standk7.46):
static x1 104.0->84.8uV tt / 110.3->93.9 ss, eff x1 70.4->36.4uV,
x4 SNDR20 worst 86.15/86.23dB (was 85.17/85.31), x2 85.76/85.91,
x1 85.06/85.32 thin. Trim range/LSB/temp box preserved/improved,
ripple unchanged, Idd unchanged, +4.1k um2/core. xN reduction not
adopted: trim MC/startup/dynamic MC/layout owed, x4 fallback.
0 fully qualified, AFE not closed.
Report: mission109_dac_flicker/REPORT.md
