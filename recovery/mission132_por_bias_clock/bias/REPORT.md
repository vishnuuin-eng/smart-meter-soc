# Mission132b BIAS bottom-up layout (GF180MCU 5LM)
No push, production HOLD, AFE not closed, 0 fully qualified.
Schematic exact bias049 (mission049 blocks049.spice); ideal fixtures
Ipb/Ipb2/Inb are external bandgap-mirror feeds, nodes are ports:
BIAS132 vdd vss pb_tail pb_fold pb_bias nb_cascn.
kscale is external current scaling only (LDO kscale=2, others 1);
layout is kscale-independent. One generator drives Int1/Int2/COMP/
LDO error amps.

## Devices / craft [M]
- Xmbpr pfet W10 L1 m3 diode pb_tail; Xmbnr nfet W10 L6 m2 diode
  pb_fold; Xdnb nfet W10 L8 m1 diode nxb. Unit W10 fingers, dummy
  fingers both ends, shared-diffusion islands, gate strapped both ends.
- Xsrcnb/Xdiodeb pfet W10 L2 m1 each, ratio 1:1: split 2xW5 each in
  ABBA common-centroid row (src-diode-diode-src) with W5 dummies both
  ends, shared vdd diffusion, identical surroundings. (Splitting is
  the only way to ABBA a 1-finger pair; total W/L unchanged.)
- Rnb ppolyf_u W1: 4 segments x64.285um = 257.14um total, drawn
  89,999 ohm at 350 ohm/sq (nominal 90k, -0.001%), dummy rows both
  ends, NWELL tap vdd. (Mission124 drew 85.4k; this is exact.)
- Cnb 10pF MIM 5LM cap_mim_2f0fF: 2 unit plates 50x50um = 5pF each,
  bottom plate (M4) to vss quiet net, top (M5) nb_cascn. Cap band is
  north of Rnb, NOT over the matched pair. Cap plates dominate area.
- Signal flow bottom->top: pb_bias diode -> srcnb -> Rnb/Xdnb ->
  nb_cascn/Cnb; mbpr/mbnr diodes west. Compact near-square.
- Sensitive bias trunks on east M4 spine, rail-adjacent shielding:
  order vdd|pb_tail|nb_cascn|pb_bias|vss|pb_fold|nxb, guard ring
  (p+ / M1, vss-tied) around block. No dedicated shield tracks beyond
  rail adjacency + guard ring (limit, see below).

## Area [M]
bbox [-0.4,1.6]-[128.0,136.1]um = 128.4x134.5um = 17,270um2, AR 0.955.
Coverage COMP 9.65% POLY 6.21% M1 6.07% M2 0.60% M3 2.43%
M4 32.22% M5 30.17% (M4/M5 = Cnb plates); max 100um window
COMP 12.83% POLY 10.73% M4 42.4% M5 41.6%.

## Verification [M]
- Foundry DRC variant D: geometry 0; 7 density/fill only
  (DCF.1a, DCF.1b, M1.4, M2.4, M3.4, MT.2a, PL.8). Fill owed at chip
  level; M4/M5 density passes via Cnb plates.
- LVS deep 5LM (mim_option=B mim_cap=2 poly_res=3k):
  "Congratulations! Netlists match." Extracted: MOS W/L exact incl
  dummies, Rnb 89,999 ohm L257.14 W1, Cnb 10pF A=5000um2.
- Drawing bias132_nofill.png/.svg labelled, no fills (also copied to
  ~/workspace/bias132_nofill.png, verified non-empty).

## Sim anchor vs PEX-est [M]/[E], no formal gate
Fixtures: Ipb 9/18u sink pb_tail, Ipb2 6/12u sink pb_bias,
Inb 11.5/23u source pb_fold (kscale 1/2). PEX-est [E]: Rnb drawn
89,999 ohm + lumped trunk series 15 ohm/bias net + caps pb_tail
0.15p/pb_fold 0.60p/pb_bias 0.20p/nb_cascn +0.02p to vss (estimates,
not signoff RC; Magic PEX not run). DC delta pex-anchor: pb_tail
-0.135/-0.270mV, pb_fold +0.173/+0.345mV, pb_bias -0.090/-0.180mV,
nb_cascn -0.006/-0.012mV (k1/k2, all corners), Idd delta 0.
Anchor voltages (V) / Idd (uA):
- tt27 k1: pb_tail 2.4061 pb_fold 0.8686 pb_bias 2.2488
  nb_cascn 1.4577 nxb 0.9142 Idd 32.54
- tt27 k2: 2.3422 / 0.9713 / 2.1223 / 2.1134 / 1.0334 / 65.00
- ss105 k1: 2.3492 / 0.9512 / 2.1570 / 1.5510 / 1.0084 / 32.53
- ss105 k2: 2.2720 / 1.0803 / 2.0066 / 2.2366 / 1.1589 / 64.97
- ff-40 k1: 2.4732 / 0.7851 / 2.3467 / 1.3653 / 0.8206 / 32.55
- ff-40 k2: 2.4210 / 0.8654 / 2.2415 / 1.9961 / 0.9135 / 65.03
Note [M]: at kscale=2 nb_cascn rises to ~2.0-2.24V (srcnb current
doubles through fixed Rnb/Xdnb) - schematic behaviour, not layout;
whether k2 users accept that nb_cascn is a system question, no gate
here. Gates <=105C only; ff-40 is cold corner.

## Honest limits
Density fill owed; no signoff RC/Magic PEX, no post-layout MC/noise/
mismatch (ABBA pair matching unproven by MC), no startup/POR transient
with real bandgap mirror feeds (ideal fixtures only), bias trunk
shielding = rail adjacency + guard ring only, EM/IR not checked
(currents are uA-class), bulk/DNWELL as drawn (pfet bulk vdd, nfet
bulk vss), Cnb bottom-plate parasitics not extracted. AFE not closed,
0 fully qualified, production HOLD, no push.
