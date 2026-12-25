# Mission057 bandgap compact redesign — CONDITIONAL / production HOLD / local only, no push

Date: 2026-12-25 overnight local-only. GF180MCU 3.3V, ngspice-42,
-40..+105C. Baseline = mission052 `bandgap_casc22` (found on disk in
`goals/.../recovery/mission052_iter/src/variants052.spice`): servo
input W480L2 x2, pmir W60, pcas W240L4, mirror unit W10L2 + cascode
W40L4, PNP 10x10 x10, resistors W4: R1 114u R2 1072u XRpb 2864u
XRnb 3264u XRpcb 2864u XRseed 40000u (40mm) XRseed2 2720u, plus
bias_gen_lp2 R888k ideal, Cpg 50p, Cvref 47p (task) / 100p (052 PSRR).
Task-stated baseline area MOS 69k um2, resistors ~138k um2.
New design: `bgcompact.spice`. Measured unless labelled estimate.

## Redesign (what shrank and why)
1. **Seed**: XRseed 40mm deleted. Active detector: weak PMOS pullup
   W0.5L20 charges `st`, NMOS seed W0.5L8 pulls `pg` down; detector
   NMOS gates=vref (W8L1) + nt2 (W20L1) pull `st` down, seed off.
   No DC seed current into nt1. XRseed2 function retained (vref->nt1
   TC-boost current, found necessary for TC-zero at 1.216V) but as
   ppolyf_u_3k W1 L280 (840k) vs 2720u W4 ppolyf_u_1k.
2. **Servo bias**: bias_gen_lp2 + XRpb/XRnb/XRpcb deleted entirely.
   Servo bias currents are mirrors of Icore (tail gate=pg, fold
   gate=nn, ncasc gate=nb from diode stack). Cascode biases vbc/nb
   from diode stacks at ~3uA; vbc sink is gate=vdd long NMOS
   (bootstrap: sink gated by nn deadlocks, measured and fixed).
3. **Servo shrink**: input W480L2 -> W160L4, pmir W60 -> W40,
   pcas W240L4 -> W160L2, fold W50L2 -> W40L8, ncasc W20L4 -> W28L8,
   tail W80 -> W28. Long-L fold/ncasc/input for mismatch (MC below).
   Headroom sizing retained from casc22 lesson (big pmir/pcas):
   servo error 1.3-2.7uV all PVT corners incl ss105 (casc22: -62..-3uV).
4. **Mirrors**: unit W10L2+cascode W40L4 -> W24L2 + W24L1 (matching
   area up, gate area down). Icore 5.5uA, output fingers scaled
   (ibn 9, icn2 13, NMOS sinks W6.6) for 12/12/24/18uA outputs.
   NMOS sinks now cascode (casc22: plain).
5. **PNP**: 10x10 x10 -> 5x5 x10 (Q1 x1 / Q2 x8 / Q3 x1, parallel
   instances, par= does not scale Is in this PDK). Finger PNP
   5x0.42 tried: TC-zero Vref fell to ~1.194V, rejected.
6. **Resistors**: R1/R2 ppolyf_u (350ohm/sq, tc1=-90ppm/K) W4 -> W2,
   R1 57u (9.98k) R2 581u (101.7k) ratio 10.19. Same type mandatory
   (ratio TC cancels). ppolyf_u_1k variant simulated (same ohms):
   box TC 40ppm/K vs 20, area saving only ~1.7k um2 — rejected.
   ppolyf_u_3k (tc1=-1670ppm) only for seed2 where TC is functional.
7. **Caps**: Cvref 47p -> 7p, Cpg 50p -> 3p, both MIM 2fF/um2
   M3M4 stacked over core (plate 3500+1500 um2). MOS-cap model
   caused ngspice timestep-too-small aborts, not used.
8. **Trim**: R2 segmented, LSB 1.5u length = 1.21mV, range +/-42u
   = +/-34mV (+/-3sigma MC). Trim switches (6x W10L0.5 est) NOT in
   spice — ideal length only, Ron/mismatch NOT_QUALIFIED. TC penalty
   measured: code +/-21u box TC 59/30ppm, +/-42u 106/73ppm.
   Digital gain cal preferred (TC then untrimmed), as casc22 concluded.

## Measured electrical (op PVT, .ic near operating point; tran-verified equal)
- Vref tt25 1.21615V. PVT 18 pts: 1.2084 (ff105) .. 1.2219 (ss25).
- Box TC -40..105C: tt 20ppm/K, ss 16, **ff 29 FAIL vs <=25**
  (endpoint ff -26ppm/K). Retained FAIL, not relaxed.
- Line 3.0/3.3/3.6V tt25: 1.21615/1.21615/1.21615 (delta <0.1mV).
- PSRR AC: DC >95dB (cancellation, do not over-claim), 100kHz
  48.6-51.4dB, 1MHz 41.2-41.6dB tt/ss105/ff105. PASS >=40 to 1MHz
  with Cvref7p+Cpg3p. (Cvref4.7p+Cpg2p gave 38dB @1MHz FAIL;
  Cvref10p+Cpg5p gave 44.5dB.)
- Idd (incl diode loads) tt25 108uA, ss-40 72, ff105 158.
  Outputs tt25 ibp/ibn/icp1/icn2 = 12/12/24/18uA.
- MC op n=30 tt25 global+mismatch: Vref mean 1.2160 sigma 11.3mV
  (casc22 unchopped sigma 13.9mV n=12, chopped 7.9mV — small-n,
  indicative only). Servo offset sigma 626uV.
- Startup tran: locks all cases. Peak Vref: tt 20u ramp 1.217V,
  ss-40 20u 1.219V PASS; **slow ramps FAIL overshoot**: tt 200u
  1.922V, tt 2ms 1.915V, ss105 200u 1.800V, ff-40 200u 1.954V.
  Root cause: at intermediate Vdd the FC servo stack + core-derived
  bias cannot hold pg (pg rails low, mirrors max) until Vdd~2.3V.
  Settles to final by end of ramp+400us in all decks. POR/bias_valid
  blanking mandatory (POR42 owner-reserved). Overshoot <3.3V device
  rating but reference invalid during ramp — retained FAIL.

## Area (analytic estimate, same model both designs, `area_estimate.py`)
Model: MOS (Wtot+4)(L+2.6)x1.35, resistor L(W+2)x1.15, PNP cell
18x18 / 12x12, +20% guard/routing, MIM caps stacked (plate separate).
- bgcompact: MOS footprint 12,973 (gate 4,371), resistors 3,901,
  trim switches est 352, PNP 1,440, cap plate 5,125.
  **Footprint est 22,398 um2.**
- casc22 same model: MOS 18,485 (gate 6,760), resistors 389,505
  (seed 40mm dominates), PNP 3,240, cap plate 48,500 (47+50p MIM).
  Footprint est 493,476 um2. Model differs from task-stated
  69k/138k baseline (finger-pitch/serpentine assumptions), so use
  ratios within model: MOS x0.70, resistors x0.010, caps plate x0.11.
- Floorplan drawing `floorplan_bgcompact.svg` (~250x112um block plan).
- Drawn MOS core `BGCOMPACT_MOS.gds` (klayout.db generator adapted
  from mission053, unit finger W6 drawn, servo widths approximated):
  300x235um generator-inflated (stitch trunks/island-per-finger —
  NOT the compact footprint claim). DRC subset (assumed GF180
  width/space): 12 violations (metal1/metal2 space x6 each).
  Density comp 13.0% (win30 max 35.6%), poly 7.2%.
  LVS-lite LayoutToNetlist MOS3 extraction: 256 devices vs 233
  intended fingers + 26 dummies = 259 (3 merged, L8 rows),
  32 nets. Bulk/well, W/L compare, resistor/PNP/MIM layout:
  NOT_RUN. Foundry DRC/LVS decks NOT_RUN (KLayout binary Qt absent,
  as mission053). Netgen not installed.

## Retained FAIL / NOT_QUALIFIED
FAIL: ff box TC 29ppm/K vs 25; slow-ramp startup overshoot
1.80-1.95V; trim TC penalty at large codes (106ppm at -42u).
NOT_QUALIFIED: noise/flicker NOT_RUN (servo input area 1/3 of
casc22, unchopped noise expected worse than casc22 67uVrms vs 20uV
gate — chopped servo still needed if that gate applies); trim
switches; layout of resistors/PNP/MIM, foundry DRC/LVS, PEX,
post-layout sim; MC n=30 small, no tran MC; detector static
current (~pullup, est 1-2uA) not separately measured; PSRR above
1MHz, load transient / ref-buffer interaction; bias output
accuracy over PVT (ibp 7.1uA ss-40 .. 17.5uA ff105, resistor-corner
dominated as before).
Production HOLD. Nothing pushed.

## Files
bgcompact.spice (design), bgcompact_1k.spice (rejected resistor
variant), run_bg.py (tran harness), op_bg.py (op/AC/MC harness),
area_estimate.py, floorplan.py + floorplan_bgcompact.svg,
gen_layout.py + BGCOMPACT_MOS.gds + BGCOMPACT_MOS_nofill.svg,
verify.py + verify_results.json, layout_info.json,
intended_netlist.spice, decks/, results/*.json, MANIFEST.sha256.
Next: (1) slow-ramp overshoot: POR-gated shunt or independent servo
bias (resistor-fed as ppolyf_u_3k W1, ~1.6k um2) trade study;
(2) ff TC curvature compensation; (3) chopped servo if noise gate
applies; (4) real layout (shared diffusion, resistor/PNP/MIM)
+ foundry DRC/LVS.
