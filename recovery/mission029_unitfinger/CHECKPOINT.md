# Mission 029 — Clean unit-finger OTA + signal-flow floorplan (for Vishnuu review first)
Offline, 0 sims, production HOLD, 12 blockers open, capability 3/9. No ledger crushing, no fit claim.

## Clean sizing [P] Wunit=10µm, L∈{0.5,2,4,8}, m=par=fingers
| device | orig W/L | clean | W/L dev | WL orig→clean |
|---|---|---|---|---|
| tail | 80/2 | 8f×10/2 | 0% | 160→160 |
| input pair | 130/1.8 | 14f×10/2 | −3.1% | 234→280 |
| fold pair | 123/8.83 | 11f×10/8 | −1.2% | 1086→880 |
| n-cascode | 44.7/4.47 | 4f×10/4 | 0% | 200→160 |
| p-mirror | 67.1/2.24 | 6f×10/2 | 0% | 150→120 |
| p-cascode | 268/4.47 | 24f×10/4 | 0% | 1200→960 |
Core gate 5900→4960 µm²/OTA (−16%) with ratios preserved ≤3.1%. Input WL up (flicker −0.78dB, σ −8.6%); fold/cascode WL down ~20% (flicker +0.9dB each contributor, σ +11%) — net must be simulated, not claimed.

## Flicker contributors [M prior shares] input ~49.5%, fold ~35%, mirror ~11.5%, other ~4%
Shrink options if chopping kills in-band flicker [E]:
- B fold 11→6f: flicker PSD ×1.35 (+1.30dB) unchopped, fold σ×1.41
- C B + p-cascode 24→12f: PSD ×1.47 (+1.66dB), σ×1.41 both
- D fold 11→3f (pre-×4): PSD ×2.05 (+3.12dB), σ×2
Decision needs chopped-noise evidence (CHOPPED_NOISE_BLOCKED retained) — do not shrink on arithmetic alone. Mismatch σ penalty applies regardless of chopping; trim range must cover it.

## Finger cell estimates [E pitch=L+2µm, row h=14µm, +2 dummies, 3µm guard/side]
Input ABBA 126×20=2520; fold 126×34=4284; n-casc 66×20=1320; p-mirror 62×20=1240; p-casc 108×48=5184; tail 46×20=920. OTA core cells ≈15,468 µm², bounding ≈140×180µm stacked with routing channels [E]. Excl switches/clamps/trim/caps. This replaces gate×3.25.

## Floorplan
floorplan029.svg — signal flow W→E per channel ×3, caps adjacent switches/OTA, trim mirrored to nd1c/nd2c, bandgap central, digital east guarded, AVDD/AVSS rails planned. Frame size is output, not input.

## Next
Vishnuu review of drawing/sizing → simulate clean vs core125 identical conditions (separate approval/gates unchanged) → draw cells in Magic → DRC/LVS/PEX separately.
