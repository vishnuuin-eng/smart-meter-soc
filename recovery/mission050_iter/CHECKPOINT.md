# Mission050 iter — CONDITIONAL_PASS (local only, production HOLD)

2026-12-24/25 overnight local-only. No push, no ZIP. GF180MCU 3.3V,
ngspice-42, -40..+105C. Inputs: Mission047 lpf_adc verdict (pick B:
LPF + bandlimited driver fc~1MHz, en<=50nV/rtHz, Cb=20pF) and
Mission048 comp_bg checkpoint (comp delay 340ns ss-40, kick CM ~20mV;
BG PSRR 35.7dB FAIL, noise 81uVrms FAIL, MC sigma 11.2mV, Cpg50).
Gates provisional engineering gates, NOT customer/regulatory specs.
Parallel missions saturated CPU (load >20); matrix reduced vs plan
(MC n=12, fewer corners), Pool(6) runner run050b/c/d.py. All numbers
below measured in decks/ logs/ raw/ unless labelled estimate/analytic.

## 1. Transistor driver (047 pick B) — ota_drv2, Ibias=3uA unit
FC follower, input PMOS m48 L4 (W480u, WL=1920um2 ea), tail m4,
fold m12 L4, mirror m8 L4 / cascode-mirror m16 L4, resistor-fed
bias_gen_lp (Rpb 717k / Rnb 817k ideal resistors in TB — poly
realisation NOT_QUALIFIED). Load Cb20p+Cs2p=22pF.
- fc (closed-loop -3dB): tt27 1.00MHz; PVT 0.79 (ss/tt 105C) ..
  1.26MHz (ff-40); Vdd 3.0/3.6V 0.89/1.12MHz. PASS vs fc~1MHz,
  spread -21/+26% (047 warned fc500k->1.9% sampled gain err; here
  worst fc 0.79MHz, gain-err sensitivity NOT re-measured, cal/
  temp-table still required).
- Phase at fc -52..-55deg all PVT, no peaking (gain_dc 0.99999):
  PM healthy by closed-loop phase; true loop-gain PM NOT measured.
- Idd 49-55uA PVT (52.1uA tt27) = 0.17mW/ch. Above 047 estimate
  0.05-0.1mW/ch — estimate superseded.
- Offset: systematic ~0mV tt/ff, ss-40 -0.27mV; CM sweep tt27
  +3.71mV @0.5V, -2.36mV @2.6V (absorbed by system cal per 047,
  CM dependence is not). MC mismatch n=12 tt27 sigma=0.98mV,
  mean -0.29mV.
- Noise: en@100kHz 36.3nV/rtHz tt27 (46.1 ss105, 28.1 ff-40)
  PASS en<=50nV white. **Flicker FAIL retained**: en@500Hz
  121nV/rtHz tt27 (141 ss105), integrated 10-500Hz 5.06uVrms
  (5.84 ss105) vs 047 spec <=0.2uV — 25x over. Enlarging input
  WL 480->1920um2 + mirror/fold x4-8 only cut en500 155->121nV
  (ota_drv->ota_drv2): flicker is NOT input-pair-area dominated in
  this model/topology. Note arithmetic: even white 36nV over
  10-500Hz integrates 0.80uV, so the 0.2uV flicker spec as handed
  down is inconsistent with en<=50nV unless CDS/decimation
  referral applies — referral freeze needed (owner/system), spec
  NOT relaxed here. Chopping/AZ driver is the real fix path,
  NOT tried this iteration.
- SC kickback/settling (Cs2p precharged 1.65V, Ron500 switch,
  phi1=534ns, Vin=1.65+/-0.16V): droop 13.2mV, sampled err at
  end-phi1 0.66mV tt27 (matches 047 behavioral 0.64mV), ss-40
  0.69/0.15mV, **ss105 1.38/1.35mV** (fc drop). Cb=40pF tt27:
  droop 7.2mV but err 1.67mV (fc halves) — Cb20p confirmed.
  Uniform-gain-like, cal'able at tt; ss105 temp dependence remains.

## 2. Bandgap — casc9 pick (cascode + seed fix + big servo)
Iterations: casc (PMOS cascode mirrors only) PSRR 35.7dB unchanged
— **mirror-lambda hypothesis falsified**. Root cause was startup
seed resistor vdd->nt1 (2M: dIseed/dVdd couples straight into core
balance). casc9 = casc + Rseed 2M->10M + vref-seed 680k to nt1 +
servo ota_big (input m48 L2) + R2 retrim 1072->1269u length
(seed-current change shifted Vref 1.216->1.139V at old R2).
- PSRR tt27: DC 49.3dB, 100kHz 47.4dB — PASS vs >=40dB (was
  35.7/35.2). ff-40 50.0/46.9, ss-40 46.8/39.1 (100k marginal
  FAIL), **ss105 15.6/36.7dB FAIL** (see below). 1MHz 18dB FAIL
  all variants (Cpg/pg-node feedthrough; supply filtering still
  needed if 1MHz ripple matters).
- Line 3.0/3.3/3.6V (pre-retrim R2): 1.1377/1.1387/1.1400V =
  +3.8mV/V (was +16.5mV/V).
- Vref/TC at R2=1269u: tt 1.2129/1.2153/1.2166V (-40/27/105C),
  box TC ~21ppm/K; ff 1.2152/1.2171/1.2152. PASS <=50ppm/K.
  **ss105 Vref 1.2459V FAIL** (+30mV; nt1-nt2 servo error 3.0mV
  vs 0.56mV for 048 base servo — ota_big servo gain/headroom
  collapse at ss105, nt~0.55V CM). Cascode widening x3 (casc10)
  changed nothing — cascode-headroom hypothesis falsified.
- Startup Cpg=50pF: tt/ss-40/ff-40 ramps 1u+20u peak = final
  (no overshoot), settle1% 19-40us. **ss105 startup FAIL**:
  stuck vref 0.525V at 90us, Idd 46uA (degenerate point, seed
  too weak / servo dead at ss105). **Slow ramp 200u tt peak
  1.431V FAIL retained** (048: 1.48-1.53V; POR/bias_valid
  blanking still mandatory, POR42 owner-reserved).
  Servo2 (input m96 L4, casc2/3/4) gave PSRR 47.7-49.4dB and
  noise 53-56uV but fast-ramp peak 1.99-2.87V FAIL (gate-cap
  loading of nt nodes) — rejected. Mirror-fed servo bias
  (casc2/3) not needed for PSRR and broke startup — rejected.
  Vref-seed 450k (casc5) PSRR 50.2dB but TC 284ppm/K FAIL —
  rejected.
- Noise: tt27 61.4uVrms 1-500Hz (base 82.4, big-servo 67.6,
  casc 65.7, casc2/servo2 56.1) — **FAIL retained** vs <=20uV.
  Servo flicker x R2/R1 (~9.4) dominates (en500 1.06uV/rtHz);
  area scaling is weak (same lesson as driver). ss105 186uVrms
  FAIL (servo collapse). Fix path: chopped/AZ servo or reference
  filtering at DAC — NOT tried, next iteration.
- Trim vs sigma: MC mismatch n=12 tt27 (casc9, R2=1269u)
  mean 1.2161V sigma 9.08mV (048: 11.2mV n=21; small-n, PNP/R
  mismatch coverage unverified, sigma may be understated).
  R2 trim design: LSB = 6u length step = 2.29mV/code measured,
  5-bit +/-16 codes = +/-36.7mV = +/-3.3sigma(11.2mV) /
  +/-4.0sigma(9.1mV). **TC penalty measured**: box TC code0
  20.8, +/-8 codes 29.0/68.7, +/-16 codes 80.9/114.7ppm/K —
  single-temp R2 trim trades TC; codes beyond ~+/-8 break
  <=50ppm/K. Trim switch Ron/mismatch/area NOT included
  (ideal length change). 2-temp or ratio trim needed if full
  range used.
- Idd tt27 120uA (048: 131uA); PVT 82 (ss-40) .. 181uA (ff105).
- Cpg=50pF area (MIM/MOS) still not floorplanned — cost retained.

## 3. Comparator — t2x2 pick, bandgap-fed verified
Variants ss-40 Vid1mV delay (fixed-voltage tails, 048 fixture):
base (1,1,3,4,1) 320ns; **t2x2 (stage2 tail m1->m2) 240ns**;
t1t2x2 171ns (energy 21.0 vs 12.3pJ ss-40); t2x3 215ns;
t2x2+ln6/lp2 279ns (worse — rejected); t1t2x2+ld2 205ns.
Pick t2x2 (delay/energy balance; t1t2x2 if margin prioritised).
- Pick PVT Vid1mV fixed-tail: worst ss-40 240ns, ss27 183,
  ss105 152, tt 57-98, ff 36-60ns; all correct. PASS vs 400ns
  budget with 1.67x margin at worst corner (was 340ns/1.18x).
- **Bandgap-fed tails** (casc9 icp1/icn2 into diode loads pb_t1/
  pb_t2, BG settled 30us): ss-40 delay **146ns @1mV**, 143ns
  @5mV; tt27 108/102, ss105 109, ff-40 103ns; all correct.
  BG-fed currents at ss-40 exceed fixed-voltage fixture —
  048 fixed-voltage delay was pessimistic. Energy in BG-fed
  decks includes BG static (~198pJ/500ns window) — comp-only
  energy from fixed-tail decks: tt27 45.7pJ @1mV (base 33.8),
  ss-40 12.3pJ. At 819.2kHz x3ch ~112uW dynamic estimate.
- Kickback floating 2pF tt27 Vid5mV: CM max +18.3/+18.6mV,
  final +15.6/+15.9mV, differential residual -0.31mV (PASS
  differential, CM system risk retained as 048). ss-40 CM max
  +12.9/+13.2mV. **Neutralization caps falsified**: 20fF cross
  caps va->inn/vb->inp worsen CM to +23.5/+23.8mV, 40fF to
  +28.7/+29.0mV (CM swing of va/vb dominates, wrong sign for
  CM). Diode-load x2 (ld2) negligible (18.25/18.57mV).
  Mitigation remains system-level: OTA holds integrator node
  during decision / CM headroom absorbs ~19mV.
- Offset MC not re-run (048 sigma 0.86mV tt27 stands; t2x2 does
  not change input pair/loads, stage2 offset referral may shift
  — NOT_QUALIFIED).

## Retained FAIL / NOT_QUALIFIED
FAIL: driver flicker 5.06uV vs 0.2uV spec (referral freeze
needed); BG noise 61.4uV vs 20uV; BG ss105 (Vref +30mV, PSRR
15.6dB, noise 186uV, startup stuck 0.525V); BG slow-ramp peak
1.431V; BG PSRR@1MHz 18dB; trim TC at |code|>~8; comp CM
kickback ~19mV system risk; neutralization caps.
NOT_QUALIFIED: layout/DRC/LVS/PEX all blocks; driver loop PM
(true loop gain), bias resistor poly realisation, Cb MOS-cap
Vco/leakage, LPF R TC; BG trim switches, Cpg area, PNP/R MC
coverage; comp offset MC for t2x2, metastability Vid<1mV;
chopped/AZ servo+driver (proposed, not designed).
Production HOLD unchanged. No push, no ZIP (parent).

## Files
run050.py (decks/functions), run050b/c/d.py (parallel matrix),
results.json, comp_from_log.json, src/ (048 copies + variants050
.spice: ota_big/drv/drv2/servo2, bandgap_casc..casc10, comp_v2),
decks/ logs/ raw/, MANIFEST.sha256.
Next: (1) ss105 servo fix (bias/headroom/startup assist);
(2) chopped/AZ servo + driver flicker; (3) driver noise-referral
freeze; (4) trim TC-safe scheme; (5) then layout.
