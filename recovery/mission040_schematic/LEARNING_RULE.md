# AEIC learning rule (Mission040)
RULE tail-density-pm-coupling: In a PMOS-input folded cascode, check tail
current-per-finger vs input current-per-finger before area sizing: tail Vov
set by density, not total W, starves saturation at ss/low-VDD/high-CM
(12 vs 3.6 uA/finger -> Vov 476mV, -174mV margin). Fixing saturation alone
can DROP phase margin (branch current falls, nd pole drops: PM 39.2->31.6deg);
widening input to save headroom collapses PM further (input cap). Co-optimise
tail density + input fingers against margin AND PM AND noise WL together;
smallest-area point may narrow the input (in10->in8) at a quantified flicker
cost (+25% sampled noise) - state that trade, never hide it.
Falsifier: a variant meeting margin>=+50mV ss105, PM>=35deg ss, area<=3060um2,
CM1.65, with sampled noise <=3.43uV ss105 would supersede the pick.
