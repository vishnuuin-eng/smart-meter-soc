# Mission139 — complete analog post-layout sims (PVT/MC/noise)
2026-12-29 GF180MCU 3.3V, gates <=105C, cold -40C. NO PUSH,
production HOLD. **Verdict: NOT closed — 3 layout-level FAILs
found, 0 failures retired, 0 fully qualified.** This is the
post-layout pass doing its job: failures caught before tapeout,
not chip-in-silicon failures. No spec relaxed.

Latest layouts tested: BG x2 + LDO Mission136; PGA/Int1/Int2/
COMP/POR/BIAS/CLK Mission134. Method per slice in sub-reports:
fresh Magic extraction + lumped-cap PEX [M sim + E lumping] for
BG/LDO/PGA/ADC; as-laid augmented netlist + lumped routing caps
[E] for POR/BIAS/CLK (Magic tech parse BLOCKED there, retained).
Signoff RC (series R + coupling), density fill, EM/IR, assembly
routing/pin map remain owed everywhere.

## FAILs (fix before any closure claim)
1. **LDO as-drawn `na` short** [M]: layout NA shorts ota_I
   cascode na (1.383V) to attenuator na (1.335V), in generator
   since M130, invisible to augmented LVS. As-drawn ss105/ff-40
   OP latch (vout -0.567/-0.804V), tt27 startup never starts.
   Fix: rename net, redraw, DRC/LVS, re-PEX; same-name net audit
   owed on all blocks.
2. **BG vout clock injection** [M]: dynamic x2 ripple ~3.30mVpp
   all 9 PVT (sch 95-106uVpp), vout mean 1.21714-1.21825V;
   ablation proves bch/bchb->vout ~19fF into cap-less vout.
   Nominal dyn error +1.83mV tt27 vs 1.824mV gate; on M112
   dynamic worst ~3.13mV FAIL [E]. Fix: shield/reroute bch
   and/or explicit Cout (~2pF).
3. **LDO PSRRmin intent+PEX** [M] vs 30dB gate il5m: ss-40
   27.00, tt-40 27.94, ss27 28.17, ss105 29.27dB FAIL
   (tt27 30.26, ff 38.5-40.2 PASS); coupling caps cause most
   of -5.5dB tt27 loss, fb coupling largest. Fix after #1:
   fb shielding/reroute, re-PEX; compensation revisit if needed.

## Passing / conditional per block
- **PGA** [M+E]: PVT 9/9 PASS gain +0.185..+1.031% (gate +-2),
  asym <=0.121% (<=0.5), ripple <=25.1mVpp, Idd 0.367-0.406mA;
  MC ss105 n=16 gain/asym 16/16, offset sd 554uV (no gate,
  outlier preserved); fold PEX ss105 0.4869uV PASS (<=0.55),
  fold MC 16/16 max 0.5451uV. Rf recentre owed (+0.87% centre).
- **Int1/Int2** [M+E]: Int1 PVT median step err -0.022..+0.010%,
  worst -0.067% (ss105@3.0 headroom -0.58% anchor); Int2 PVT
  +0.051..+0.170% all 9. Idd ~0.155mA each.
- **COMP** [M+E]: kick <=0.1496mV PVT, MC n=16 offset sigma
  0.601mV, kick max 0.1326mV PASS vs 0.176mV, decision 16/16
  @1mV and 5mV.
- **SNDR20 roll-up** [E]: BG 33uV -> 85.57dB, 39uV -> 85.13dB
  PASS >=85dB, margin +0.13..0.57dB only, BG binding. BG noise
  effective total 27.2/24.5uV tt27/ss105 vs 38.9uV gate PASS
  [E retention]; static x2 fnoicor=1 64.23/70.64uV.
- **BG trim/startup**: trim 16 seeds static 16/16 max err
  1.108mV box 4.54ppm/K (PEX caps DC-open); startup nb
  overshoot 34.4-63.7mV, ss-40 63.7mV exceeds POR42 50mV
  scale (flag; POR42 owner-reserved, not executed).
- **LDO other**: vout 2.4921-2.4928V, Iq 526-543uA, inrush
  56.1mA tt27 (board limit owed), brownout backfeed
  12.9/23.8mA, noise 49.1uVrms 0.1-500Hz, MC n=24 sigma
  1.90mV, OP-harness latch 3/24 retained class; 3k matching
  scenario-only (no Pelgrom in model).
- **POR** conditional: assert delta 223 (ss-40, below 091
  floor 239 — new flag) to 431mV, hyst 23.8-33.7mV, brownout
  up 3.003V dn 2.895-2.933V, MC n=16 no failures, Idd
  2.37-5.74uA.
- **BIAS** conditional, flag worsens: replica currents stable
  ~2%, startup t90 8.9-9.8us; real ppolyf_u Rnb gives
  nb_cascn k2 1.82-2.52V (ss worst) — headroom acceptance
  owed before k2 use. Noise 212uVrms 1Hz-1MHz fnoicor=1,
  no frozen spec [U].
- **CLK** conditional at iref12.5uA: PVT delays divA
  21.5-25.5/cmdB 49.4-57.7/chbr 63.8-75.2/divB 70.2-81.8ns
  (faster than intent), overlap 0.0ns, en=0 outputs 0V, MC
  divB sd 1.53ns. **iref18 incompatible** (divB -27%): PGA
  iref18 must not share this reference; own ~10-12.5uA/DLL
  decision owed. True jitter [U].

## PPA
Drawn analog 1.502mm2 (M136 sum); PGA+ADC 194,557um2/ch,
POR+BIAS+CLK 83,263um2, BG x2 713,763um2, LDO 121,657um2.
Power tt27 approx: PGA ~1.2mW/ch, BG x2 0.85mW, LDO Iq
0.53mA, CLK 87.8uW, POR 11.9uW.

## Closure decision
Analog is **not closed**. Next slice (one by one): (1) LDO na
rename+redraw+same-name audit all blocks, (2) BG bch shield/
Cout, (3) LDO fb coupling/PSRR, then re-run this PEX suite;
then density fill, signoff RC, EM/IR, assembly routing.
Owner gates unchanged: POR42, foundry fnoicor query, LDO board
inrush + AFE-rail/pad freeze, nb_cascn k2 acceptance, clockgen
iref/DLL, craft verdicts. Staged local only (121-139 unpushed;
pushes through 120, smart 587d544, AEIC 1ea114b).

Sub-reports: bg_ldo/REPORT.md, pga_adc/REPORT.md,
por_bias_clk/REPORT.md (+ results.json, probe139.py each).
