# Mission103 summary - flicker budget freeze + fix candidates
Budget frozen dual: F-SNDR BG target <=34.2uV/ceiling 68.4uV (0.1-500Hz f1,
SNDR20>=85 incl BG; prior 86.69 excluded BG, incl =78.1dB), F-ENERGY
<=0.01% power/1s (factor2 V&I). No spec relaxed. BG sin15+mir15+DEM+
servo-chop static 104uV [M], eff+buf 74-81uV [E], tran ripple 28uVpp;
x2core avg 56-60uV est, wl6chop 62-67uV est. PGA w1.75 fold est
0.470uV (inmir WL falsified). Flicker NOT closed vs SNDR, 0 fully
qualified, no push. Next buffer AZ + dual-core averaging sim.
Report: mission103_flicker_freeze/REPORT.md
