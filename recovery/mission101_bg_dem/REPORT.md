# Mission101 BG DEM+WL flicker design
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C. Owner go-ahead after Mission100. Verdict: DEM+WL candidate
simulated; flicker NOT closed vs provisional/SNDR budgets, passes
energy-accuracy allocation. 0 fully qualified. Foundry query prepared,
NOT sent (owner gate).

## Design
3x3 PMOS DEM matrix rotating mirror branches 1/2/3 among nt1/nt2/vref,
switches at cascode-source side (x->cx): drain-side variant measured
-8.1mV vref drop (Ron at low Vsg) REJECTED; source-side drop absorbed
by cascode, OP exact. Make-before-break overlap 200ns (dead-time variant
ripple 19.3mVpp REJECTED). WL: mirror+nfet W&Lx2 (+sin x2 option).
Anchor reproduced exactly: base 245.11uVrms 0.1-500Hz fnoicor=1 tt27,
vref 1.207454, Idd 120.87uA [M].

## Static noise [M] tt27 f1 (DEM switches frozen identity)
base 245.1 | mir+nfet WLx2 166.8 | DEM alone 245.1 (switch penalty
~0, OP exact) | DEM+mir+nfet 166.8 | DEM+mir+nfet+sin 160.1 uVrms.
Static noise cannot show DEM benefit (no PNoise in ngspice [U]).

## DEM flicker residual [E] from measured PSD shape
Mirror var share 53% (Mission100). DEM at fdem moves mirror 1/f to
sidebands; in-band residual = PSD_mir(fdem)*500Hz: 18.8uV @6.4k,
9.1uV @25.6k, 2.6uV @102.4k (base sizing). With WLx2 mirror PSD/4:
total estimate sqrt(non-mirror var + residual) = ~133uVrms @25.6k
(sin variant). Estimate only; tran-noise/PNoise/silicon owed.

## DEM ripple [M] deterministic tran, 25.6kHz, mir+nfet WLx2
No Cnt, Cv47p: vref 3.87mVpp, nt 95-139mVpp (servo disturbed).
Cv470p: vref 0.435mVpp. Switch w10->w5: 0.211mVpp.
+Cnt1/Cnt2 20pF on nt1/nt2, w5: vref 0.208mVpp, nt ~5.6-5.9mVpp.
BEST w2 switches + Cnt20p + Cv470p: vref 76uVpp, rmsdev 16.9uV
@25.6k (out of 500Hz band), mean shift -57uV, nt 2.2-2.3mVpp.
Cnt100p: nt ~1mVpp but vref rmsdev worse (56.6uV), area 5x.
Costs: Cnt 20p MIM ~10k um2 each [E 2fF/um2]; Cv470p must be
external/board cap (on-chip impractical) - BOM/pin decision owed;
DEM clock gen 25.6kHz 3-phase owed (derive Fs/32=25.6kHz).

## Budget options (owner freeze required, none relaxed here)
A SNDR-derived 24uVrms: FAIL (133 est, 5.5x)
B Mission099 provisional 68uV: FAIL (2x)
C Energy 0.01% alloc 122uV: marginal FAIL (133, 1.09x)
D Energy 0.1% alloc 1216uV: PASS (even base 245 passes; =0.02% rms)
Recommendation: freeze D/C hybrid - BG flicker is slow multiplicative
gain drift, energy integration averages it; prove at AFE PVT/MC with
system SNDR incl. BG noise before claiming A. If A is mandatory,
no WL/DEM variant reaches it; need foundry fnoicor answer (f0 would
give ~40uV est) or architecture change (chopped reference + filter).

## Foundry query
FOUNDRY_QUERY_PREP.md prepared, NOT sent. Needs owner channel +
OWNER_FILL + send approval.

Retained: DEM residual [E] not [M], ripple mean shift -57uV trim
interaction, Cnt area, external Cv BOM, clock gen, MC/PVT/layout/PEX,
full trim MC at 1.2164V (Mission099) still owed. Next: owner budget
freeze + Cv external decision, then AFE PVT/MC.
Rerun: python3 scripts/run101.py
