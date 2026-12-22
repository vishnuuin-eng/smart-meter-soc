# MISSION005 P1 — Exact W40/L1.5 wide-swing cascode 1:4 GF180 qualification

Prelayout, ngspice-42 (`~/workspace/tools/ngspice/bin/ngspice`), GF180MCU
`nfet_03v3`, models `~/workspace/pdk/gf180mcuD/libs.tech/ngspice/{design,sm141064}.ngspice`,
deck style reused from `../mission004/cascode_elec`. No push/ZIP, no edits outside
this directory.

**Exact cell:** wide-swing (low-V) cascode NMOS sink 1:4. Unit bottom + cascode
W=40 µm (4×10 µm), L=1.5 µm; ref = 1 unit, out = 4 units (16×10 µm);
Vb generator diode W=10 µm (1×10), L=1.5 µm @ Igen. Bottom gates = ref top node,
cascode gates = Vb. Gate area 615 µm² incl. generator; extra generator branch
100 µA (total supply 600 µA / 1.98 mW @3.3 V if out branch is on same rail).
All devices `m=par` — required: model mismatch area is `par_weff=par*(w-par_w)`,
so `par=m` gives correct mismatch σ scaling.

**Targets (not relaxed):** Iref=100 µA, Iout=400 µA @Vout=1.65 V, |err|≤2 %,
Rout≥500 kΩ (±250 mV secant about 1.65 V, cross-checked ±25 mV), Vov
(bottom and cascode) ≤300 mV. Compliance: no numeric target was given, so it is
reported explicitly three ways — comp98/comp99 (lowest Vout with Iout ≥98/99 %
of Iout@1.65 V, interp), compSat=Vmid,out+Vov,cas, and compRout500 (lowest Vout
with sustained local Rout≥500 kΩ up to 1.65 V) — plus saturation margins
Vds−Vdsat.

**Budget: 137/150 ngspice decks** (1,352 OP points + 10 transient), early-stop
armed on nominal-reproduction / parse / identical-MC-sample failure (none
triggered). 137 deck files, logs + transient `.dat` retained. One failure
preserved: first startup parse shifted wrdata columns by one vector (time is
the first wrdata vector) giving absurd Vb=3.3 V/I=1.6 A in
`logs/run_qual_stdout.txt`; circuits/decks were correct, reparsed offline in
`run_phase2.py` at zero extra decks, parser fixed in `run_qual.py`.

**Nominal reproduction vs mission004 exact-W40 tt:** err +0.196 % and
Rout 1068 kΩ reproduced exactly. comp98 0.343 V here vs 0.363 V in mission004
is sweep-resolution only (finer Vout grid; fine sweep 0.342 V), not drift.

## Verdict

**PASS at nominal generator current (Igen=100 µA): PVT 27/27, mismatch,
startup.** **FAIL / risk preserved:** generator starvation (Igen=75 µA
Rout=494 kΩ on exact W40 — mission004's 516 kΩ was the W36 sibling and does
**not** reproduce), bottom device biased below Vdsat at every PVT point,
Rout≥500 kΩ only for Vout≥0.60–0.75 V (not at comp98), Vov margin only 9 mV
at ss/125 °C, and absolute current tracks the reference generator
(resistor-fed err −17.6…+18.5 % while ratio err stays +0.18…+0.23 %).

## PVT — full factorial 27 (corner tt/ss/ff × VDD 3.0/3.3/3.6 × T −40/27/125 °C)

All 27 PASS err/Rout/Vov. VDD rows are identical within each corner/T because
Iref/Igen are ideal sources and Vout is fixed — supply sensitivity lives in
the reference/generator, measured separately below (resistor-fed). Unique
corner/T rows (VDD 3.3 shown; 3.0/3.6 identical):

| corner/T | err % | Rout kΩ (±250/±25 mV) | Vov b/c mV | Vb V | Vtop V | Vmid,out V | comp98/99 V | compSat V | sat marg b/c mV |
|---|---|---|---|---|---|---|---|---|---|
| tt −40 | +0.208 | 933/943 | 181/171 | 1.123 | 0.928 | 0.150 | 0.285/0.320 | 0.320 | −25/+1331 |
| tt 27 | +0.196 | 1068/1087 | 221/208 | 1.136 | 0.897 | 0.183 | 0.343/0.385 | 0.391 | −35/+1254 |
| tt 125 | +0.197 | 1220/1220 | 278/263 | 1.154 | 0.853 | 0.230 | 0.434/0.478 | 0.493 | −52/+1144 |
| ss −40 | +0.164 | 978/980 | 190/179 | 1.248 | 1.044 | 0.154 | 0.290/0.329 | 0.333 | −25/+1322 |
| ss 27 | +0.155 | 1114/1111 | 231/218 | 1.265 | 1.015 | 0.188 | 0.350/0.392 | 0.406 | −35/+1243 |
| ss 125 | +0.155 | 1259/1282 | **291**/275 | 1.288 | 0.973 | 0.237 | 0.444/0.489 | 0.512 | −52/+1130 |
| ff −40 | +0.254 | **901**/909 | 173/163 | 0.999 | 0.813 | 0.146 | 0.279/0.310 | 0.309 | −25/+1340 |
| ff 27 | +0.241 | 1040/1042 | 211/198 | 1.009 | 0.780 | 0.178 | 0.337/0.376 | 0.377 | −35/+1265 |
| ff 125 | +0.246 | 1190/1190 | 266/251 | 1.021 | 0.732 | 0.224 | 0.423/0.464 | 0.474 | −51/+1158 |

Ranges: err +0.155…+0.254 %, Rout min 901 kΩ (ff/−40 °C, 1.80× target),
Vov max 291 mV (ss/125 °C, **9 mV margin — thin**), comp98 0.279…0.444 V,
compSat 0.309…0.512 V. gm/Id bottom 5.1…8.5. **Bottom saturation margin is
negative at every point (−25…−52 mV, Vds<Vdsat):** the wide-swing bias point
puts the bottom device at/below the saturation edge by design; compSat is
therefore an estimate, not a both-devices-saturated proof. This is exactly
why Rout has the Igen cliff below.

## Generator-current sensitivity (the 516 kΩ @75 µA check)

| Igen | cond | Vb V | err % | Rout kΩ | Vov b/c mV | comp98 V | verdict |
|---|---|---|---|---|---|---|---|
| 50 µA | tt 27 | 0.990 | +0.567 | **286** | **361**/208 | 0.332 | FAIL Rout+Vov |
| 75 µA | tt 27 | 1.069 | +0.401 | **494** | 247/208 | 0.338 | **FAIL Rout** |
| 75 µA | ss 125 | 1.198 | +0.300 | 595 | **327**/276 | 0.427 | FAIL Vov |
| 75 µA | ff −40 | 0.947 | +0.537 | **411** | 193/163 | 0.280 | FAIL Rout |
| 85 µA | tt 27 | 1.097 | +0.317 | 644 | 232/208 | 0.341 | PASS |
| 90 µA | tt 27 | 1.110 | +0.276 | 749 | 227/208 | 0.342 | PASS |
| 90 µA | ff −40 | 0.979 | +0.360 | 629 | 178/163 | 0.280 | PASS |
| 100 µA | tt 27 | 1.136 | +0.196 | 1068 | 221/208 | 0.343 | PASS |
| 125 µA | tt 27 | 1.197 | +0.062 | 3425 | 214/208 | 0.335 | PASS |

**516 kΩ @75 µA does not hold on exact W40: Rout=494 kΩ (FAIL), ff/−40 °C
411 kΩ.** Rout is a cliff in Igen (494→644→749→1068→3425 kΩ for
75→85→90→100→125 µA) because low Vb starves the bottom device's Vds.
Measured safe floor: 85 µA tt / 90 µA ff−40 pass; keep nominal 100 µA and do
not starve the generator (consider sharing one Vb generator across instances
to amortize, per mission004). Low Igen also inflates Vov,bottom (top node
rises to force Iref through the starved cascode): 361 mV @50 µA.

## Compliance fine sweep (VDD 3.3, Vout 0.05…3.3 V)

| cond | compErr2 V | comp98 V | comp99 V | compSat V | compRout500 V | local Rout kΩ @0.4/0.5/0.65/0.8/1.0 V | err @2.5/3.3 V % |
|---|---|---|---|---|---|---|---|
| tt 27 | 0.337 | 0.342 | 0.378 | 0.391 | 0.65 | 25/219/532/714/874 | +0.48/+2.93 |
| ss −40 | 0.283 | 0.287 | 0.321 | 0.333 | 0.60 | 124/355/581/714/839 | +0.51/+3.40 |
| ss 125 | 0.438 | 0.443 | 0.486 | 0.512 | **0.75** | 5/21/311/633/919 | +0.36/+2.05 |
| ff −40 | 0.268 | 0.272 | 0.307 | 0.309 | 0.60 | 165/382/575/685/781 | +0.63/+3.76 |
| ff 125 | 0.413 | 0.419 | 0.461 | 0.474 | 0.725 | 6/38/385/658/906 | +0.47/+2.37 |

Explicit compliance statement: **current accuracy holds down to
Vout≈0.44 V worst-case (comp98, ss/125 °C; comp99 0.49 V), but Rout≥500 kΩ
holds only down to Vout=0.60…0.75 V** (local Rout at 0.4 V is 5…165 kΩ).
Spec the load accordingly: Vout≥0.75 V if Rout matters, ≥0.49 V if only
current matters. High side: err crosses +2 % at Vout≈2.85…3.28 V.

## Mismatch (model `sw_stat_mismatch=1`, global off, `par=m`, unseeded agauss, @1.65 V)

| cond | n | mean µA | σ µA (%) | min–max µA | within ±2 % | mean±3σ err % | Rout min/med kΩ |
|---|---|---|---|---|---|---|---|
| tt 3.3 V 27 °C | 50 | 400.81 | 1.98 (0.495) | 396.9–405.4 | 50/50 | −1.28…+1.69 | 975/1074 |
| ss 3.0 V 125 °C | 30 | 400.62 | 1.30 (0.325) | 398.1–403.5 | 30/30 | −0.82…+1.13 | 1196/1261 |

Per-die |err|≤2 % is credible (mean+3σ=+1.69 % tt; σ rel. uncertainty
~10 % at n=50, ~13 % at n=30). Rout≥500 kΩ in 80/80 samples. Vb σ≈1.3–1.5 mV.
Global process variation is off in MC (corners covered by PVT matrix);
samples are unseeded per invocation — decks/logs/samples preserved in
`results.json`, exact rerun will draw new samples.

## Startup transient (Rload to VDD sized for Vout≈1.65 V, Cload 1/10 pF)

10 decks: VDD+Iref+Igen synchronous PWL ramps 0.1/1/10/100 µs tt, 1 µs
ss/−40, ff/125, 10 µs ss/125 @3.0 V, Cload 10 pF, and resistor-fed ref+gen
(Rref=24.03 kΩ, Rgen=21.64 kΩ sized 100 µA tt/3.3 V) 1 µs tt + 10 µs
ss/125 @3.0 V. **No latch-up / zero-state in any case, including
resistor-fed.** Overshoot ≤0.16 % of final; settle-to-2 %/1 % essentially
tracks the ramp (0.10 µs @0.1 µs ramp … 97.4/98.4 µs @100 µs ramp, i.e. no
post-ramp tail); Vb peak = final within 1 mV (no Vb overshoot); final
Iout 400.6–401.0 µA (err +0.16…+0.24 %) for ideal-source cases, Vout,final
1.646–1.648 V. Resistor-fed ss/125 @3.0 V settles to 342.0 µA (−14.5 %
absolute — reference-resistor value, ratio preserved, see below), no latch.
Load model is a simple R+C; bandgap/reference startup itself is not modelled.

## Resistor-fed supply sensitivity (real VDD sensitivity)

Rref/Rgen sized 100 µA @tt/3.3 V; both branches move with VDD/corner/T:

| cond | Iref µA | Igen µA | Iout µA | err vs 400 % | ratio err % | Rout kΩ | Vov b/c mV | comp98 V |
|---|---|---|---|---|---|---|---|---|
| tt 27, 3.0 V | 88.1 | 87.6 | 353.4 | −11.66 | +0.219 | 1099 | 205/193 | 0.329 |
| tt 27, 3.6 V | 111.9 | 112.4 | 448.4 | +12.09 | +0.177 | 1048 | 235/222 | 0.361 |
| ss 125, 3.0 V | 85.3 | 82.0 | 341.8 | −14.54 | +0.198 | 1179 | 269/250 | 0.414 |
| ff −40, 3.6 V | 115.4 | 118.6 | 462.7 | +15.68 | +0.205 | 962 | 187/177 | 0.292 |
| ss −40, 3.0 V | 82.3 | 82.8 | 329.7 | −17.59 | +0.187 | 1071 | 169/159 | 0.270 |
| ff 125, 3.6 V | 118.2 | 116.9 | 474.0 | +18.50 | +0.233 | 1057 | 293/277 | 0.451 |

Mirror ratio and Rout are supply-robust when ref and generator track
(ratio err +0.18…+0.23 %, Rout 962–1179 kΩ); **absolute ±2 % requires an
accurate Iref (and Igen≥~90 µA) from the reference/bandgap** — a resistor
reference fails absolute current by up to ±18 %.

## Limits / next

Prelayout only: no DRC/LVS/PEX (mid-node/Vb parasitics will move the
Rout cliff), no noise/PSRR beyond resistor-fed supply check, no bandgap
startup, MC global-off + unseeded, startup load is R+C only. Before freeze:
post-layout PEX rerun of PVT+Igen cliff (Igen floor is the binding
constraint), confirm Vout≥0.75 V in application or accept Rout<500 kΩ below
it, and reference-generator accuracy budget (Iref absolute, Igen≥90 µA
measured floor, 100 µA nominal).
Files: `run_qual.py`, `run_phase2.py`, `decks/*.spice` (137), `logs/*.log/.dat`,
`results.json`, `summary.json`, `summary.txt`.
