# Mission112 dynamic shift + trim freeze (schematic completion slice)
2026-12-28 GF180 3.3V schematic only, layout gated, NO push,
production HOLD, <=105C gates, no spec relaxation.
Verdict: **trim target frozen, dynamic gate 128/128**. Failures
retired: 1 schematic-level (trim-target/dynamic-shift owed since
110/111), 0 fully qualified. AFE schematic slices complete;
layout/PEX, dynamic-chain MC, clock gen, ADC charge dump,
foundry fnoicor query (owner gate) remain — AFE NOT fully
qualified, production HOLD.

## 1. Anchor [M]
Mission111 nominal OP reproduced: tt27 1.202828 (111: 1.202827),
ss105 1.210571 (1.210569), ff-40 1.201394 (1.201392); <=2uV
(full-precision standk/standw vs rounded in 111 report).

## 2. Dynamic mean shift [M]
Curvature stack bg111_r2s15 (sin14mir15chop, standk6.405,
standw14.705), nominal trimmed codes tt112/25 ss106/41 ff118/14.
Shift = dynamic chain vout mean (DEM+servo-chop+SC-notch+
chop2 buffer, 24cyc, last 12 averaged) - static frozen-phase
OP vref, same codes. 24 tran decks x1/x2 x tt/ss/ff x
-40/27/85/105C, all completed.
- x1 shift +0.236..+0.490mV, mean +0.393, sd 0.078mV.
- **x2 (chosen) shift +0.262..+0.510mV, mean +0.418, sd
  0.078mV** — confirms 109 +0.43mV on pre-curvature stack;
  shift grows with temp and ff>tt>ss. Hold-window mean within
  1uV of full mean. Ripple vout x2 78-113uVpp.
- x2 Idd tran tt27 257uA, ss105 260uA, ff105 386uA.

## 3. Trim freeze [M]
111 static errs + measured x2 shift(corner,temp): as-is target
1.2164V dynamic gate 127/128 worst 2.317mV (seed618); mean
compensation only (-0.418mV) still 127/128 worst 1.898mV —
static target itself sat +0.40mV above gate centre.
**Frozen static trim target = 1.21555V** (delta -0.85mV from
1.2164V; centres dynamic err mean ~0; 128/128 arithmetic for
delta -1.20..-0.50mV, worst-min at -0.92mV).
Full 128 trim MC **rerun measured** at frozen target (same
seeds/flow/gates as 111): static gate **128/128**
(glob64/64 max0.978, ss32/32 max1.452, ff32/32 max0.819mV;
0 saturation; box max 9.18ppm/K; cc 86-139, pc 5-54).
Dynamic gate (static MC errs + measured nominal shift):
**x2 128/128, worst 1.714mV (ss seed607 -40C), mean +0.037mV,
box max 8.84ppm/K** vs gates 1.824mV/25ppmK. x1 also 128/128
worst 1.687mV. Trim-on-vout in production would absorb shift
directly; frozen static target is the equivalent for static
trim flow. Retained: shift spread over mismatch MC unmeasured
(nominal shift per corner/temp applied), dynamic-chain MC,
pplus_u matching/layout, clock gen, ADC charge dump.

## Schematic status after 112
PGA096/111 (gain/asym/fold MC16/16), LDO108 (PSRR>=31.45dB),
BG x2 curvature+DEM+chop+notch (SNDR20 est ~85.7dB [E111],
trim dynamic 128/128), comparator/Int2, POR/bias_valid —
schematic slices complete at conditional level. Next: layout
(drawn AFE channel, matching/dummies/guards, DRC/LVS/PEX),
then post-layout PVT/MC. No push (110/111/112 staged local).
Rerun: python3 scripts/run112.py anchor|dyn|freeze|trim
(dyn ~30min, trim ~35min uncached; raw/logs excluded from ZIP).
