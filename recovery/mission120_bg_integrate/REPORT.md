# Mission120 BG x2 integrate — routing DRC LVS PEX sim
2026-12-28 GF180MCU, production HOLD, NO push, staged local.
AFE NOT closed, 0 fully qualified.

## Layout integration [M]
1025.9x813.0um = 834,046um2 (0.834mm2) AR1.262, fill 75.8%,
+7.5% vs 119 estimate (routing channels/gaps/power/guard).
Mirrored A/B, shared notchbuf centre. Routing M3 7.4mm,
M4 trunk 8.2mm, M5 27.1mm, 94 top ports, guard ring,
antenna diodes. Sensitive A/B lengths match <=0.1um except
vref delta 92um. Detail REPORT_LAYOUT120.md, bg120_x2.gds.

## DRC/LVS honest — stack decision blocking
5LM variant: 0 routing geometry, 61 density, but MIMTM
x10,846 (aux/const/notch MIM caps are 4LM devices).
4LM variant: 367 (M4 top-metal pitch + density), M5 unchecked.
LVS: 5LM top/core/ptat match, aux/const/notch fail (MIM
extraction); 4LM BG119 blocks match, core snd/ssc unconnected.
No routing short/open reported. Owner decision: (a) 5LM +
redraw MIM M4/M5, (b) 4LM + core snd/ssc edge escape,
(c) keep as evidence. NOT a DRC/LVS pass.

## PEX sim [M, sim/REPORT_SIM120.md]
112 schematic x2 + 1,157 PEX caps (~17.9pF, 116/119 sources),
18 decks tt27/ss105/ff-40 stat/start/dyn pex vs sch.
Dynamic vout 1.216399/1.216702/1.215626V, ripple 98/93/87uVpp,
Idd ~257-263uA, shift +0.33..0.40mV (trim target unchanged).
Startup all start, nb overshoot pex +53/+46/+61mV (ff-40 flag
for POR42). Limits: PEX caps only, no routing RC, ideal clocks,
116 extracted-device delta -1.5..-3.2mV not reproduced, no MC/noise.

## Retained
Metal-stack decision, density fill, bulk/DNWELL, EM/IR,
trim/clockgen not drawn, routing PEX, trim MC with PEX delta.
Next: owner stack call -> fix MIM or core escape -> rerun
DRC/LVS -> PGA bottom-up.
