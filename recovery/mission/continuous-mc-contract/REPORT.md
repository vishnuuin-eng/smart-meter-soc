# Continuous checkpoint — MC contract disposition analysis (2026-12-22)
**Verdict: CONDITIONAL_PASS offline analysis; OWNER_APPROVAL_REQUIRED. 0 live/MC invocations. REG C05 deterministic PASS / MC FAIL retained, adoption HOLD, F5 preferred research, candB fallback.**
Resume smart 1a12fc4 AEIC 4b0d1c2. MC203/AZ60/blind18 not approved/run.
## Finding: contract defect, not sample luck
dxmax=a+k|offset|: cold k659.7uV/mV a+5.1 r0.9997 residRMS10.3 max19.1; tt k671.7. Offset-removed cold mean5.1 sigma10.4 max24.2 mean+3s~36uV vs500. Folded-normal cold predicted mean+3s1865.9 P(pass)=0; 500uV equiv |offset|<=0.750mV=0.79sigma_cold, incompatible with 0.70mV tt sigma spec ~9x. Sigma needed cold <=0.076mV (mu obs) / <=0.288 (mu=0). tt sigma0.720 n60 95%CI[0.610,0.878] gate FAIL retained. Bias nb corr -0.09/-0.17 not driver. candB hot residual+2138uV proves true settling visible after offset removal.
## Options (no silent weakening)
A1 Pelgrom HOLD x157/x11 area, x2 pair breaks 5400 cap. A2 AZ/CDS GO feasibility, only unamended-contract + fnoicor1 path, budget207max (60+147). A3 trim HOLD cold shift-0.602. B split contract GO owner amendment: offset-removed extraction, limits unchanged 500/500/0.70, dual reporting, cold offset spec from ADC cal budget, budget151max. C relax HOLD against (cold needs >=1814=3.63x). D larger n HOLD P(pass)=0 budget368 predicted FAIL.
Recommendation GO B conditional ADC cal path + A2 feasibility parallel; HOLD adoption/A1/A3/C/D.
## Layout/IP/AEIC/smart
AFE R0 396.9k vs330 keepout +66.9 no fit; sigma tiers T1 x1.06 T2 x1.39, T3 sizing-unclosable; POR>LDO>RTC contracts. AEIC lesson pre-register systematic/random/dynamic rows + reachability check; dx evaluator UNREGISTERED fences/abstain, 8-test regression spec. Critical path MC/flicker78.3-79.4/20mV67.4-68.3/freeze unsigned/routing259/chV startup all decision-bound.
PPA die3.3x3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown. Gates adoption/flicker/freeze/KLayout/RD012/3h unchanged.
