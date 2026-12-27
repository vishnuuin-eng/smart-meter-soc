# Mission099 BG only
2026-12-27 GF180 3.3V schematic only layout gated NO push production HOLD POR42 not executed ≤105C.
BG NOT closed/NOT_QUALIFIED, 0 fully qualified. Failures retired: 1 schematic-level (trim saturation) + trim-target candidate.
1 Trim MC standk3.7 fresh seeds: glob n64 64/64, ss n32 32/32, ff n32 31/32 (seed721 -40C -1.877mV vs 1.824 gate, curvature). 0/128 saturated, const tail 1e-7..1.6e-5 (was 0.94%). Target+0.4mV subset worst24 24/24, full MC owed. ss PTAT raw tail 1.9% (final pc max52/63, iterative flow absorbs).
2 Hysteresis: detector base 4-7mV, POR 23-30mV. XRfb and Xhys fixes both rejected integrated (Xhys slow-ramp chatter stEp<=22). Base 32/32 start, nb+max33.1<=50mV, chatter1/32 benign. Containment=bias_valid dwell+POR.
3 Flicker: vref noise 0.1-500Hz 72uVrms fnoicor0 / 245uVrms f1 vs provisional 68uV budget. Outside-amp 57% variance (ideal-amp deck), amp 43%. Chopping only -24% rms f1 => DROP chopping. Flicker FAIL retained; levers: system budget, foundry fnoicor, mirror DEM.
PPA Idd121uA tt27 (184 ff105), drawn28.3k um2, layout est 57-113k um2. Next: full MC at target1.2164, flicker budget/DEM, then AFE PVT/MC per owner sequence.
