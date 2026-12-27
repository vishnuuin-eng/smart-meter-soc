# Mission103 Flicker budget freeze + BG/PGA fix candidates
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production
HOLD, <=105C. Owner: "do budget freeze and fix the flicker".
Verdict: budget FROZEN (dual energy+SNDR, no spec relaxed); fix
candidates simulated [M]+[E]; flicker NOT closed vs SNDR gate.
0 fully qualified. Failures retired: budget ambiguity (1), servo-chop
ripple risk (1 schematic-level). AFE NOT closed.

## 1. Budget freeze (binding until owner revises)
Band definition: vref noise integrated 0.1-500Hz, fnoicor=1.
<0.1Hz drift/aging is a separate budget (no data, foundry query owed);
long averaging must not be used to claim flicker disappears.
- F-SNDR (binding): total SNDR20 >=85dB at 20mVpk/50Hz in 500Hz,
  BG multiplicative noise INCLUDED. Total input noise budget
  0.795uVrms. BG design target <=34.2uVrms (25% power alloc),
  hard ceiling <=68.4uVrms (100% power, Mission099 provisional 68
  retained). Mission100 "24uV" corrected: it used pk as rms;
  correct alloc25 is 34.2uV. Ceiling unchanged = no relaxation.
  With PGA fold 0.508uV + other (ADC/thermal, derived [E]) 0.413uV,
  BG must be <=38.9uV total for SNDR20=85dB exactly.
- F-ENERGY: BG-induced power error <=0.01% rms over 1s window.
  V and I channels both divide by Vref => factor 2 (Mission100/101
  energy budgets missed this; 0.1% alloc is 608uV not 1216uV).
  Equivalent sigma_mean(1s) <=60.8uV; from measured PSD shape
  sigma_mean(1s)=0.46*sigma_total => sigma_total <=132uV.
  Energy gate is NOT binding; SNDR gate is.
- Prior SNDR20 86.69dB (095/096) EXCLUDED BG noise. Including
  Mission102 BG+buffer est 141uV: SNDR20 = 78.1dB [E]. This was
  the hidden gap; freeze closes the accounting, not the circuit.

## 2. BG decomposition anchor (Mission102 core) [M] tt27 f1
Static (DEM frozen identity) 166.8uVrms 0.1-500Hz, vref 1.207445,
Idd 121.3uA. pfetoff 85.2 (pfet 73.9% var), nfetoff 143.7
(nfet 25.8% var), MOSoff 9.78uV (resistor/BJT thermal floor).
fnoicor=0: 49.3uV (f1/f0=3.4x; foundry query still highest leverage,
prepared Mission101, NOT sent, owner gate).
DEM-only effective [E]: 139uV + buffer 26.1 => 141uV total.

## 3. BG fix candidates [M] static + [E] dynamic residual
Dynamic residual model: DEM removes mirror var (30.9% of static var,
Mission101 calibration), servo chop removes sin+sfd share est
15-25% var [U until PNoise/tran-noise]; residual PSD at 25.6kHz
x sqrt(500). Buffer 26.1uV RSS added.
| candidate | static uV [M] | eff+buf uV [E] | SNDR20 dB [E] | tran ripple |
|---|---:|---:|---:|---:|
| anchor DEM only | 166.8 | 141 | 78.1 | 27uVpp |
| mir15 DEM | 153.6 | 131 | 78.6 | - |
| mir15+servo-chop | 153.6 | 106-116 | 79.5-80.1 | 27uVpp |
| sin15+mir15+chop | 104.0 | 74-81 | 81.8-82.3 | 28uVpp |
| wl6+chop (mir/servo W&Lx3 rel102) | 83.0 | 62-67 | 82.9-83.3 | 27uVpp |
| sin15mir15chop x2 cores avg | 104/core | 56-60 | 83.4-83.7 | not sim |
| sin15mir15chop x4 cores avg | 104/core | 43-46 | 84.4-84.7 | not sim |
Servo chop design: input TG swap (nt1/nt2->sin gates) + branch NMOS
swap (snd->snc), fchop=fdem=25.6kHz synchronous, transitions
T/4,3T/4 (>3us from notch sample middles). Tran [M]: ripple
27.0uVpp identical to anchor, mean shift +853uV identical:
chop is ripple-free through existing SC notch. Static switch
penalty ~0 (166.82 vs 166.81uV).
Key levers/falsified [M]: mirror W&Lx1.5 166.8->153.6, x2 ->148.7;
sin W&Lx1.5+tailx1.5 ->121.8 (servo gm lever, tail must scale with
sin or OP collapses: sin15 alone vref 0.60V REJECTED, tail2 OP
collapse REJECTED); fold W&Lx1.5 ->162.2; wl4 (mir/servo x2)
101.0 but tran ripple 467uVpp in no-chop deck (retained anomaly,
wl4chop static 101.0, tran not run); wl3 OP degenerate REJECTED
(OP-validity gate); buffer W&Lx2 noise 26.1->23.0 but offset
+0.59->+6.42mV REJECTED, x4 offset +9.25mV REJECTED.
Energy [E+MC]: sin15mir15chop power err 0.0056% rms/1s PASS
F-ENERGY; x2core 0.0042%, wl6chop 0.0047%. Analytic PSD-shape and
PSD-shaped MC (8 seeds) agree within ~15%.

## 4. PGA fix candidate [M] static-plateau + fold [E]
Base w1.25 fold 0.538uV (template deck; 096 real-resistor 0.508).
Input+mirror W&Lx2: static 18.21->16.75uV but fold 0.538->0.563
WORSENS (PSD at fchop up) FALSIFIED for fold. Switch width is the
lever: w1.5 fold 0.515, w1.75 0.498, w2.0 0.486uV. Candidate
w1.75: fold ratio 0.926 => 096 fold est 0.470uV, MC max est
0.548->0.508uV (margin restored) [E]. Asym/gain/ripple/THD tran
at w1.75 NOT_RUN (injection up) - owed before adoption.
Chop 819.2kHz fold est 0.503 base [E], tran owed, not adopted.

## 5. Chosen path + retained
Chosen for next slice: sin15+mir15+DEM+servo-chop core (104uV
static, ripple-free) x2-core averaging + buffer auto-zero/chop
(buffer 26uV is now co-dominant; AZ est ->~8uV gives x2core total
~50uV, x4core ~36uV = SNDR target zone) + PGA w1.75 tran verify.
PPA cost x2core: +121uA, +~28k um2 drawn [E]; wl6 single-core
alternative passes 68 ceiling est but gate area x9 rel102 and
SNDR still 83.3dB - not chosen.
Retained: dynamic residual [E/U] no PNoise in ngspice, dual-core
averaging circuit not yet designed/simulated, buffer AZ not
designed, PGA w1.75 tran, corners/MC/layout/PEX, foundry fnoicor
query unsent, <0.1Hz drift budget, full trim MC at 1.2164V.
Next: buffer AZ + dual-core averaging circuit sim, then AFE PVT/MC.
Rerun: python3 scripts/run103.py noise|tran; python3 scripts/analyze103.py
