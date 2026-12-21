# P4 — AFE floorplan vs 0.33 mm² keepout (NO FIT CLAIM)

**Status: planning estimate only. Fit is NOT claimed: roll-up
0.31–0.42 mm² [E] vs 0.33 mm² keepout [M], mid ≈0.36 exceeds it.
No layout started, no adoption, nothing pushed.
Source: ../day2-prep/PHYSICAL_PLAN.md.**

## Frame [M]
South keepout [380,380]–[2030,580] µm = 1650×200 µm = 0.33 mm²,
hard obstruction + M2/M3 routing obstructions; SRAM row at y=580;
die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm². Height 200 µm is the
binding dimension: blocks >~180 µm usable height must split/rotate.
Int1 cap array 0.024 mm²/ch (~155×155 µm sq [E]) fits height.

## Proposed strip floorplan [P, to be proven by layout]
```
x:380                                                        2030
y580 ┌─SRAM row (fixed)──────────────────────────────────────┐
     │ ch-V: Int1caps│OTA1│OTA2│comp │ ch-I: same │ ch-N: same│
y380 │ bandgap+bias_gen+decap (shared, centre) │ guard/rails  │
     └────────────────────────────────────────────────────────┘
```
Rules: 3 identical channel slices (matching/reuse), shared
bandgap+bias centre (star nb/pb routing, per-OTA decap 1–5 pF [E]),
phi clocks shielded, no clock crossings over n1 (Cp budget vs
733 fF baseline [M]), supply/ground star, substrate guard rings,
stress keepout at strip edges, cap arrays common-centroid.

## Roll-up [E, multiplier 2.5–4× gate area]
6×OTA 0.056–0.090; bias+replica incr. 0.002–0.020; Int1 caps
0.072 [M basis]; Int2 caps 0.018–0.036; bandgap ~0.075 [U single
est.]; comparators 0.010–0.020 [U]; switches D-27 0.010–0.030
(undesigned); decap 0.018–0.030; routing/guard 20–30%
0.052–0.097. **Total 0.31–0.42 vs 0.33 — fit unproven.**
F5 saves ~0.026–0.042 vs candB [E]; AZ/CDS adds ~0.009–0.015,
ping-pong +0.03–0.05 (would break low-end fit), branch-chop
switches 2–6 kµm² [E] (P3, unapproved).

## Levers if over (owner-visible trades)
Replica bias deletes Rnb/Rpb layout (4–8 kµm² pair [E], P1);
cap dummy-ring optimisation (ring = 3.4× [M], matching trade);
decap sharing; bandgap layout first to replace [U] estimate;
keepout renegotiation = digital floorplan change ⇒ freeze/A0
impact, owner gate. Sequence when gate opens: primitives →
OTA cell DRC/LVS/PEX → bias cell → caps → comp/bandgap/switches
→ AFE assembly extracted sim → chip macro. KLayout DRC blocked
(A3); Magic 8.3.715 only until install approved.
