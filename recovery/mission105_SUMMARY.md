# Mission105 x4-core BG flicker - summary
2026-12-27 schematic only, NO push, production HOLD, layout gated.
x4 averaging circuit-proven: static 51.99uV tt27 ratio 0.4997 [M],
tran Idd 499uA hold ripple 11.1uVpp tt27, corners clean dynamic.
SNDR20 incl BG 84.96-85.22dB tt27 / 84.80-85.07 ss105 [E] vs 85 gate:
STRADDLE, worst-case FAIL. Flicker NOT closed, 0 fully qualified.
PPA: 1.65mW, ~273k um2 [E] (dual 256uA/~160k). Energy PASS.
MC tran-settle n=16: core sigma 3.26mV -> averaged 2.17mV.
Next: foundry fnoicor query + dynamic-residual measurement before
freezing x4; then AFE PVT/MC. Report: mission105_x4bg/REPORT.md
