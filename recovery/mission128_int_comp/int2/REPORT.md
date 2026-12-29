# Mission128b Int2 layout bottom-up (5LM)

Owner direction: Int2 layout, native 5LM compact fingering/multipliers/
CC/dummies, DRC/LVS/PEX sim same tools as Mission124 PGA. No push.
Production HOLD, AFE not fully qualified, 0 fully qualified.

## Schematic found (authority)
Mission094 freeze: k=0.25, a2=b2=0.0625, Cs2=Cd2=0.25pF, Cf2=4pF.
Circuit = `adc/ota_fc_v3.spice` (PMOS input FC OTA, Ibias 12uA) +
SC network of `mission094_int2/decks/int2_*_cf4_*.spice`: S1 ns2-vx1
phi1, S2 ns2-vcm phi2, S3 nb2-vcm phi1, S4 nb2-n2 phi2, S5 ncd-vdac
phi1, S6 ncd-vcm phi2, Srst out-n2 rst. Switches were ideal ron20 in
094 with a TG w2/L0.5 variant tested; layout uses that TG w2/L0.5 for
all 7 switches (rst included). bias_gen is shared/excluded (ports
pb_tail/pb_fold/nb_cascn), same convention as Mission124 PGA bias.
Excluded also: DAC bit-select switches (vdac is a port, as in 094),
clockgen/non-overlap drivers, CL=1pF comparator load, dither caps.
OTA is ota_fc_v3, NOT FC-mid milestone OTA (094 retained item stands).

## Findings while flattening (real, fixed/retained)
1. **Net-name short caught**: 094 cap node `nd2` collides with OTA
   internal fold node nd2 when flattened. Cap node renamed `ncd`
   (switches S5/S6 + Cd2 top). LVS vs augmented alone would NOT have
   caught this; schematic audit did.
2. **mnc1/mnc2 bulk=nd1/nd2 is not layout-realizable in plain
   substrate** (needs DNWELL isolated p-well; same class as BG SNC
   bulk decision, Missions113-121). Laid out bulk=vss, augmented
   netlist is as-laid, sim below compares original vs as-laid vs PEX.
   DNWELL-vs-schematic-change decision retained for owner.
3. mpc1/mpc2 bulk=nb/no kept as drawn: separate NWELL bulk groups in
   one ABBA row (NW.2b_LV 1.4um spacing enforced by group gap).

## Layout (gen128.py, Mission124 primitives)
Signal flow bottom->top: SW TG (N|P rows, shared-diffusion order
S1 S2 S6 S5 S3 S4 Srst, dummies) -> CAP band -> IN+FOLD -> NCASC+
TAIL+MIRROR -> PMIR cascode; east M4 trunk spine (21 tracks).
- True fingering: continuous active islands, shared S/D diffusion,
  dummy fingers both ends tied to tap strip, gate heads top+bottom.
- IN mp1/mp2 W120/L2 ABBAABBA 2-row cross-quad CC (12x10u ea);
  FOLD mnf1/2 W50/L2 ABBA 2-row (10x5u ea); NCASC mnc1/2 W40/L4
  multiplier unit blocks (2-finger units ABBA, 2 rows); TAIL mtail
  W80/L2 2 rows; MIRROR mpref/mpout W30/L2 ABBA row; PMIR mpc1/2
  W120/L4 ABBA blocks, 2 rows, separate NWELL bulk groups nb/no.
- Caps: Cf2 = 4x1pF MIM plates (32x15.625um) in quadrants, Cs2/Cd2
  0.25pF plates (10x12.5um) on centre axis: coincident centroids.
  Bottom plate to driven net (Cf->out, Cs/Cd->nb2), top to sensitive
  (n2/ns2/ncd). Cf plate is 4x Cs unit area, not identical-unit bank
  (retained matching caveat; ratio by area, CC placement).
- Cell **153.6 x 188.4um = 28,938um2/channel** (x3 = 86,814um2),
  vs Mission094 estimate ~21k/ch (+37.8%): estimate excluded
  switches/routing/tap/bus overhead and assumed 18.7k OTA keepout.
  Coverage COMP21.9/POLY11.1/M4 13.1/M5 8.0%.

## Verification (same tools as 124)
- Foundry DRC KLayout GF180 5LM variant D: **geometry 0**;
  10 density/fill retained (DCF.1a x2, DCF.1b, M1.4, M2.4, M3.4,
  M4.4, M5.4, MT.3, PL.8), die-level fill class as Mission124.
  (First pass had MIMTM.1/M4.2 cap-row spacing + NW.2b_LV; fixed by
  cap row pitch 20.5->21.8 and NWELL group gap.)
- LVS deep 5LM vs augmented (as-laid): **Netlists match**.
- Magic PEX lumped caps per labelled net to vss [E] (174 caps;
  n2 165fF, out 145fF, na 150fF, nd1 105fF, nd2 95fF) into ngspice
  decks, 094 corners (tt27@3.3, ss105@3.0, ff-40@3.6) x typ/
  sum+800/sum-800, TG switches, CL=1pF:
  - Anchor replication: orig ss105 zero-sum drift -0.063mV/cyc
    (094 TG variant -0.064) [M].
  - As-laid bulk=vss: step err tt +0.35/+0.13%, ss -0.01/+0.12%,
    ff +0.72/-0.02% (orig ff sum-800 was -0.85%: as-laid is better);
    drift ss -0.031, ff +0.123mV/cyc.
  - **PEX: step err <=0.26% all corners/cases** (tt +0.12/+0.08,
    ss -0.03/+0.02, ff +0.26/+0.14%), zero-sum drift <=0.015mV/cyc,
    decision-time residual ~0.000mV, Idd 152.7-157.4uA incl bias_gen
    (~0.50-0.52mW/ch at 3.3V class, as 094).
  No step/drift gate was frozen in 094 beyond freeze bound on swing;
  numbers reported vs anchor, not promoted to a PASS claim.

## Retained limits (honest)
Density fill not drawn; lumped-cap PEX only (no R extraction, no
post-layout MC/noise/offset); mnc bulk DNWELL decision owed (as-laid
bulk=vss simmed, not owner-approved schematic change); ota_fc_v3 not
FC-mid; bias_gen/clockgen/DAC-select/CL/dither excluded; Cf plate
4x unit area; east spine + east empties dominate drawing; n2 sensitive
net routes via spine (165fF PEX); ss105@3.0V comparator latch FAIL
from 094 unchanged (freeze conditional on regulated ~3.3V); cap
matching/parasitic ratio MC, Int2 kT/C, joint comparator MC owed.
Production HOLD, no push.

## Files
gen128.py, draw128.py, sim128.py, probe128.py, run_verify128.sh,
magic_pex/run128.tcl, int2_128.gds, int2_128_augmented.spice,
info128.json, int2_128_nofill.png/.svg (PNG also verified at
~/workspace/int2_128_nofill.png), drc128.log/.lyrdb, lvs128.log/.lvsdb,
extracted128.cir, pex_caps128.json, sim/results128.json.
Rerun: gen128.py (klayout venv); run_verify128.sh;
LD_LIBRARY_PATH=~/workspace/tools/klayout-libs magic run128.tcl
(in magic_pex/); sim128.py; draw128.py; probe128.py.
