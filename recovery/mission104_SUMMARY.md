# Mission104 summary - buffer chop + dual-core BG averaging + PGA w1.75
Schematic only, NO push, production HOLD, layout gated, <=105C.
Buffer: symmetric branch (bias-noise/asymmetry root cause) + branch/
output chop + 2-cap SC post-notch: static 26.1->14.3uV [M], eff
6.1-8.8uV [E], hold ripple 10.8uVpp, offset +166uV tt, Idd 13.7uA;
vout passive gate-load only (100M/1uA falsified). AZ + chop-v1
falsified preserved. Dual BG cores (full duplicate DAC/PTAT, DEM
rotation offset, opposite servo-chop, 6-cap SC averaging): static
104.0->73.5uV ratio0.706 [M], tran ripple 110.9uVpp/hold16.4,
Idd 256.5uA; total eff 49.3-54.9uV [E], SNDR20 83.8-84.2dB vs
38.9uV/85dB gate FAIL (energy PASS). PGA w1.75 fold 0.4706uV [M]
but asym max0.341%/THD<=0.096% worsened: REJECTED, keep w1.25.
Failures retired 2 schematic-level, 0 fully qualified, flicker NOT
closed. Next: x4-core/wl6+dual/foundry fnoicor, then AFE PVT/MC.
Report: mission104_flicker/REPORT.md
