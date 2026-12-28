# Mission120B Integrated BG x2 PEX-cap post-layout simulation
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local, <=105C.
Verdict: **integrated x2 chain (2 cores + AUX/startup/chop + const/PTAT
DACs + SC notch + chop2 buffer + SC averaging) starts and settles at
tt27/ss105/ff-40 with PEX caps from 116/119 inserted; settled vout
within -7..-65uV of identical schematic control, settled ripple
87-100uVpp (schematic 96-105), Idd unchanged (+0.1..0.2uA). PEX caps
raise core-node vref switching pp 4-6mV -> 16-19mV (cf. Mission116
18.7mV) but the notch rejects it (vnotch pp ~1.15-1.20mV both).
This is PEX-CAP-ONLY on schematic devices: it does NOT reproduce the
Mission116 extracted-device vref delta -1.5..-3.2mV (caps are DC-open;
static delta here +1..2uV), so trim absorption of that delta and
as-laid-bulk effects remain owed. 0 fully qualified, AFE not closed.**

## Method / honest scope
Base deck: Mission112 `dyn112_x2_<corner>` (bg111_r2s15 cores x2 with
startup/chop/mvbn/seed2/clamp/caps inside, bg109 const DAC standw
14.705u + PTAT DAC standk 6.405, nominal trim codes tt112/25,
ss106/41, ff118/14, SC notch + buf104_chop2 + SC avg). 18 decks:
{stat,start,dyn} x {tt27,ss105,ff-40} x {pex,sch-control}, ngspice-42,
all completed, no timestep failures. `gen120.py` builds, `run120.sh`
runs (~28min 3-way parallel), `analyze120.py` + results120*.json.
PEX caps inserted (1157 cap lines, ~17.9pF total counting each coupling
once), sources stated per block:
- CORE116 (per core 456 caps, 2.67pF): `mission116_bg_pex/src/
  bg115_magic_pex.spice` Magic caps. Named-named coupling kept as real
  coupling caps between mapped schematic nets (446/core); named-anon
  lumped to vss on the named net; anon-anon dropped (5.2fF/core).
- AUX119 (per core 648fF): `mission119_bg_blocks/aux/pex_caps.spice`
  lumped wire caps (analytic estimate, Magic segfaulted in 119).
  Defect retained: `rpgm` cap (18.7fF/core) lands on a node that does
  not exist in the schematic (seedpg resistor not split) -> floating,
  singular-matrix warnings in pex logs, zero circuit effect.
- DAC119 (per DAC const 2.92pF, PTAT 1.77pF): `dac/pex119.json`
  analytic wire caps, same insertion as 119 sim decks.
- NOTCH119 (1.88pF total): `notchbuf/sim_119.spice` lumped per-pin
  caps (Magic .ext parse; internal cs/cq nodes not in per-pin list).
NOT included: extracted devices/as-laid bulk (116 delta, above),
inter-block routing (integration not drawn), PEX resistors/RC, clock
driver impedance (ideal pulse sources; clock-net caps load ideal
sources only), trim-register/clockgen, MC, noise, ADC load.
Shared nets (vref/pg/vbc) receive each block's own wire cap summed —
physical for drawn blocks; inter-block wire still missing.

## Static (vdd ramp 10us + frozen clocks, 2ms settle, last 0.2ms) [M]
DC OP note: with PEX caps the ngspice OP lands on the degenerate
solution (vref 0.57-0.73V, logs/*_opartifact.log) at all 3 corners
while schematic OP is correct — solver-path artifact, caps are DC-open;
static therefore measured by tran settle, and dyn decks recover from
the degenerate OP in tran (drift table in results120_extra.json).
| corner | vrefA/B sch | vrefA/B pex | vout pex | nbA | Idd sch->pex |
|---|---|---|---|---|---|
| tt27 | 1.215999 | 1.216001 | 1.216076 | 1.6057 | 257.1->257.1uA |
| ss105 | 1.216373 | 1.216374 | 1.216438 | 1.7167 | 259.9->259.9uA |
| ff-40 | 1.215238 | 1.215239 | 1.215333 | 1.4852 | 262.5->262.5uA |
Static vref vs frozen trim target 1.21555V: tt +0.45mV at nominal
codes (112 dynamic-shift compensation is in the target, not codes).

## Startup (vdd ramp 10us, DEM/chop/notch clocks running, 2ms) [M]
All 6 decks start (stA final 0.046-0.070V, seed released).
| corner/var | vout settled | nbA peak (over final) | vrefA over | Idd peak/final |
|---|---|---|---|---|
| tt27 sch | 1.216407 | 1.6551@36us (+49.6mV) | +141.0mV | 501/257.3uA |
| tt27 pex | 1.216400 | 1.6586@34us (+53.2mV) | +99.8mV | 549/257.4uA |
| ss105 sch | 1.216768 | 1.7598@43us (+43.3mV) | +83.3mV | 464/260.0uA |
| ss105 pex | 1.216704 | 1.7624@41us (+46.0mV) | +135.1mV | 464/260.0uA |
| ff-40 sch | 1.215693 | 1.5207@486us (+35.8mV) | +2.5mV | 565/262.8uA |
| ff-40 pex | 1.215634 | 1.5460@69us (+61.1mV) | +105.9mV | 966/262.9uA |
Settling (cycle-mean): vrefA within 1mV by ~156us (ff-40 sch 586us —
slow-start trajectory retained, also its nb peak is late at 486us);
vout within 0.2mV by ~586us (ff-40 sch 977us). nb overshoot here is
peak-minus-final on the cascode-bias nb node; pex adds +3..+25mV,
ff-40 pex +61mV exceeds the 50mV scale of the POR42 raw-nb plan —
definition/gate equivalence not claimed, flagged for POR42 owner
fills. vref startup overshoot 100-141mV (seed) is contained by
bias_valid gating per prior missions, not re-qualified here.

## Dynamic DEM+chop+notch (24cyc dyn decks; settled = last cycle /
startup last-6-cycle window) [M]
| corner/var | vout mean | vout ripple | vrefA mean/pp | vnotch pp | Idd |
|---|---|---|---|---|---|
| tt27 sch | 1.216407 | 101.8uVpp | 1.215818/4.96mV | 1185uV | 257.3uA |
| tt27 pex | 1.216399 | 98.2uVpp | 1.215862/17.75mV | 1195uV | 257.5uA |
| ss105 sch | 1.216768 | 95.8uVpp | 1.216194/4.10mV | 1163uV | 260.0uA |
| ss105 pex | 1.216702 | 92.5uVpp | 1.216252/16.13mV | 1151uV | 260.1uA |
| ff-40 sch | 1.215693 | 104.6uVpp | 1.215065/6.22mV | 1280uV | 262.8uA |
| ff-40 pex | 1.215626 | 87.0uVpp | 1.215067/19.48mV | 1175uV | 262.9uA |
(Schematic control reproduces Mission112: tt27 vout 1.216407,
101.9uVpp, Idd 257uA; ripple range 78-113uVpp in 112.)
PEX effect: vout mean -8/-66/-67uV (tt/ss/ff), ripple -4..-18uVpp
settled (last-6-cycle pp in dyn decks reads 128-160uVpp only because
of degenerate-OP recovery drift across those cycles — per-cycle pp
is the settled figure above; startup-window pp 100/94/96uVpp agrees).
Dynamic shift (vout - static vref) pex: +0.399/+0.329/+0.395mV vs
sch +0.408/+0.395/+0.455mV, inside Mission112 x2 range
+0.262..+0.510mV — frozen trim target 1.21555V needs no change from
PEX caps alone. vout error vs 1.216V nominal at nominal codes:
pex +0.40/+0.70/-0.37mV, well inside 1.824mV gate (nominal only,
no MC). nbA dynamic pp rises 34-50mV -> 56-63mV with core coupling.

## Retained / owed
1. Mission116 extracted-device delta -1.5..-3.2mV + as-laid bulk:
   NOT in these decks; trim MC with that delta still owed (116).
2. Inter-block routing PEX, RC (no resistor extraction anywhere),
   clock-driver loading/edge rates, MIM stack 4LM vs 5LM decision.
3. ff-40 startup: sch slow trajectory (977us vout settle), pex
   nb +61mV overshoot + 966uA Idd peak — POR42/bias_valid check owed.
4. No MC/mismatch, no noise/flicker re-run, no PVT beyond 3 corners,
   no ADC charge-dump load. Production HOLD, 0 fully qualified.
Files: decks/ (18), logs/ (18 + 6 OP-artifact), raw/ (18 csv, 124MB
local), gen120.py, run120.sh, analyze120.py, results120.json,
results120_extra.json. Rerun: python3 gen120.py && ./run120.sh &&
python3 analyze120.py
