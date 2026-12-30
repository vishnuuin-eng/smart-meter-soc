# Mission139 BG x2 + LDO136 post-layout PVT/MC/noise
2026-12-29 GF180MCU, production HOLD, NO push, staged local.
AFE not closed, 0 fully qualified. Gates <=105C, cold -40C.
[M]=measured ngspice, [E]=estimate/method, [U]=unverified.

## Verdict
Two layout-level FAILs found, both fixable in layout, neither
visible to DRC/LVS or schematic sim:
1. **LDO136 as-drawn na short** — error-amp cascode na shorted to
   attenuator na. ss105/ff-40 OP latch, tt27 startup never starts.
2. **BG vout clock injection** — bch/bchb->vout coupling ~19fF in
   Magic extraction steps vout 3.30mVpp, mean +1.42mV all PVT;
   nominal dynamic error +1.83mV at tt27 vs 1.824mV gate.
Plus LDO PSRRmin post-layout FAIL vs 30dB gate at ss/tt-cold
corners (intent+PEX). BG noise/trim-static/startup-nb otherwise
hold. Failures retired: 0. New failures: 3 (above).

## Method / parasitics [E]
Magic extraction fresh on Mission136 GDS (tools/magic rev715,
gf180mcuD.tech, ext2spice lvs cthresh 0.1; magic/run_*.tcl).
Caps mapped to schematic nets Mission120-style: named-named
coupling kept, named-anon lumped to vss, anon-anon dropped
(accounted in pex_stats.json). pF-unit caps included (parser
unit bug caught mid-run; Mission124 f-only parser likely missed
>100fF caps too). No series R (lumped C only, as M120/124).
- BG: 4610 caps 41.89pF; coupling 19.21pF, lumped 14.69pF,
  dropped anon-anon 8.00pF (well/diffusion-internal; junction
  caps already in device models [E]), 691 lines pex_bg136.spice.
- LDO: 756 caps 8.06pF; coupling 7.22pF, lumped 0.81pF,
  dropped 0.03pF, 250 lines pex_ldo136.spice.
Anchors reproduced first [M]: LDO sch tt27/ss105/ff-40 vout
2.492295/2.492122/2.492797V PSRRmin 35.78/34.45/43.42dB =
Mission136 exact. BG sch dyn tt27 1.216409V/101.9uVpp/257.2uA,
ss105 1.216767/95.1, ff-40 1.215701/106.2 = M112/120 sch.
BG x1 chosen static noise 84.84/93.89uV = M109 exact.
BG trim seeds 501-515 static = M112 rows exact.

## FAIL 1: LDO na net-name collision (as-drawn) [M]
Layout NA = ota_I cascode drain (1.383V tt27) shorted to
reverse-attenuator na (1.335V tt27). In gen since Mission130
(ota nb renamed nb2, na missed); augmented netlist uses same
naming so LVS passes; M136 sim was schematic-only.
As-drawn (PEX caps + 0.01ohm xerr.na-na):
| cond | vout | PSRRmin | note |
|---|---|---|---|
| tt27 OP | 2.49148V | 26.98dB | survives, degraded |
| ss105 OP | -0.567V | — | latch, gpre 3.23V |
| ff-40 OP | -0.804V | — | latch, gpre 3.24V |
| tt27 startup | -0.375V final | — | never starts |
| tt27 brownout 0.7V | min 2.452V | — | backfeed 20.9mA/0.0356uC |
Fix: rename ota na->na2 (or attenuator na->na_att) in gen,
redraw, DRC/LVS, re-PEX. All LDO below = intent+PEX unless
labelled as-drawn. Same-name audit owed for other blocks [U].

## FAIL 2: BG vout injection [M sim, E caps]
Dynamic x2 (DEM+servo-chop+SC notch+buffer, 12cyc, last-4cyc
mean, last-cycle pp), 3.3V:
| corner | vout mean pex | ripple | Idd uA | vrefA | vbuf |
|---|---|---|---|---|---|
| tt-40 | 1.217577 | 3304uVpp | 212.7 | 1.215634 | 1.216074 |
| tt27 | 1.217827 | 3302 | 257.5 | 1.215804 | 1.216348 |
| tt105 | 1.218251 | 3295 | 311.1 | 1.216153 | 1.216825 |
| ss-40 | 1.217651 | 3266 | 178.3 | 1.215788 | 1.216124 |
| ss27 | 1.217860 | 3296 | 215.7 | 1.215930 | 1.216337 |
| ss105 | 1.218181 | 3296 | 260.3 | 1.216177 | 1.216700 |
| ff-40 | 1.217135 | 3297 | 263.0 | 1.215047 | 1.215641 |
| ff27 | 1.217282 | 3296 | 319.0 | 1.215196 | 1.215859 |
| ff105 | 1.217606 | 3243 | 385.9 | 1.215459 | 1.216211 |
Sch controls tt27/ss105/
ff-40 ripple 102/95/106uVpp. vref/vnotch/vbuf match M120 PEX;
only post-avg vout steps 1.21646<->1.21961 half-cycle.
Ablation tt27 [M]: remove caps touching vout -> 1.216391V/
101uVpp (=sch); remove bch/bchb caps -> 1.216454/166uVpp;
remove all clock caps -> 1.216409/101uVpp. Culprit:
bch/bchb->vout coupling (top-level 18.24fF + notch-internal
1.09fF; vbuf->vout 30.2fF total secondary). vout node has no
explicit cap (junction + ~110fF parasitic to vss), so chop-clock
charge injection steps it. Whether 18fF top-level coupling is
real routing adjacency or floating-plate delta equivalent [U] —
either way layout must shield/reroute bch from vout and/or add
explicit Cout (2pF MIM -> step ~0.23mV [E]). Dynamic trim gate:
PEX shift delta +1.41..1.43mV (3 diag corners) on M112 dynamic
worst 1.714mV -> ~3.13mV FAIL vs 1.824mV [E arithmetic];
with vout caps removed delta -0.018mV, gate stands.
Idd ff105 385.9uA / ss-40 178.3uA at per-corner nominal codes
(no Idd gate stated; PPA note).

## BG noise [M static, E effective]
Static frozen-phase, 0.1-500Hz: x2 vout fnoicor=1 tt27
64.23uV / ss105 70.64uV, fnoicor=0 19.54/21.75uV; PEX caps
change <0.01uV (identical sch/pex). x1 chosen vref f1
84.84/93.89uV sch=pex, f0 tt27 25.95uV.
Effective [E, M106/109 retention]: x1 eff 36.4/32.4uV ->
x2 core 25.7/22.9uV, +buffer hi 8.82 + other 0.413 ->
total 27.2uV tt27 / 24.5uV ss105 vs 38.9uV gate PASS [E].
Foundry fnoicor query still unsent (owner gate); f0 numbers
show 3.3x sensitivity to that answer.

## BG trim MC [M static rerun + E PEX delta]
16 seeds glob-tt 501-516 rerun at frozen codes/target
1.21555V: max static err 1.108mV, box max 4.54ppm/K,
16/16 vs 1.824mV/25ppmK gates. Seed516 final codes are trim2
deck (repairs=1): 27C 1.215358V exact M112; trim1 OP was
degenerate in rerun (gmin/source stepping failed) — solver
artifact, tran-settle on trim1 codes 1.216018V/123.58uA.
PEX caps DC-open: s501 with A-side caps identical to 1uV at
-40/27/105C [M] — static trim unchanged by layout caps;
dynamic gate fails only via FAIL 2 shift above. Full 128-seed
M112 result not rerun; 16-seed subset + delta method stated.

## BG startup [M]
Vdd ramp 10us, clocks running, 0.8ms:
| corner | nbA overshoot | vrefA overshoot | Idd pk |
|---|---|---|---|
| tt27 pex/sch | 48.3/48.2mV | 145/150mV | 503/504uA |
| ss105 pex/sch | 43.2/42.7 | 83/85 | 463/464 |
| ff-40 pex/sch | 39.0/35.4 | 105/41 | 562/572 |
| ss-40 pex | 63.7mV | 177.5mV | 438uA |
| ff105 pex | 34.4mV | 67.4mV | 586uA |
nb overshoot vs POR42 50mV raw scale: ss-40 63.7mV exceeds
(definition equivalence not claimed, POR42 owner fills owed);
others within. vref overshoot contained by bias_valid gating
(prior missions, not re-qualified). vout final carries FAIL 2
step; ff-40 vout not settled by 0.8ms (slow-start retained).

## FAIL 3: LDO PSRRmin intent+PEX [M sim, E caps]
Gate >=30dB 100Hz-10MHz il5m (M108; sch min 31.45 all PVT):
| corner | vout | Iq uA | PSRRmin | @Hz | PSRR@819k |
|---|---|---|---|---|---|
| tt-40 | 2.492275 | 532.8 | 27.94 FAIL | 1.26M | 31.38 |
| tt27 | 2.492295 | 532.3 | 30.26 | 1.12M | 31.62 |
| tt105 | 2.492367 | 531.9 | 33.39 | 0.89M | 33.58 |
| ss-40 | 2.492184 | 527.2 | 27.00 FAIL | 1.12M | 29.45 |
| ss27 | 2.492150 | 526.4 | 28.17 FAIL | 1.00M | 28.84 |
| ss105 | 2.492122 | 525.9 | 29.27 FAIL | 0.79M | 29.27 |
| ff-40 | 2.492797 | 535.7 | 38.47 | 1.99M | 41.24 |
| ff27 | 2.492797 | 537.2 | 39.61 | 1.41M | 40.69 |
| ff105 | 2.492798 | 543.4 | 40.15 | 1.00M | 40.31 |
(sch controls tt27 35.78 / ss105 34.45 / ff-40 43.42dB.)
PEX degradation -5.5dB tt27, -5.2 ss105, -4.9 ff-40.
Supply subset pex: tt27 3.0V 27.79 / 3.6V 39.94; ss105 3.0V
29.02; ff-40 3.6V 38.77dB. Loads pex: il0.1m tt27 36.46 /
ss105 33.46dB; il10m tt27 27.83 / ss105 27.12dB.
No vm(out) peaking above 0dB (max = -PSRRmin).
Ablation tt27/ss105 [M]: vss-only caps 34.83/33.55dB (coupling
caps cause most loss); no-fb caps 32.34/31.36; no-ga/gcm
31.85/30.60; no supply->sensitive coupling 31.47/30.42.
Fix direction: shield fb/ga routing from vdd/vpre/vsw, and/or
re-tune Cc/Rz with PEX in loop (schematic requal, owner call).
vout/Iq unchanged by caps (DC-open) [M].

## LDO startup/brownout/noise/MC (intent+PEX) [M]
Startup: tt27 il0.1m r10u inrush pk 56.14mA (sch 56.0),
settle10mV 50.8us; ss105 il5m 44.36mA/63.5us; ff-40 il0.1m r10u 63.80mA/67.9us
(r1u deck timed out twice at 300s, r10u substituted). Board inrush limit still owed (58.9mA
class, M097/098). Brownout: tt27 il5m drop0.7V/10us backfeed
pk 12.87mA charge 0.0027uC vout min 2.485V; drop2.3V/50us backfeed pk 23.78mA charge 0.0026uC vout min
1.559V (200n-step deck; 100n deck timed out twice);
ss105 il0.1m drop0.7 12.68mA/0.0028uC —
consistent with M098 retired range, no regression from caps.
Noise fnoicor=1: tt27 49.13uV 0.1-500Hz / 58.93uV 0.1-100k;
ss105 55.06/65.67uV; sch=pex within 0.1uV. No LDO noise gate
stated [U vs AFE rail budget if LDO feeds AFE].
Mismatch MC tt27 n=24 mismatch-only: pex sigma 1.90mV
(n=21, mean 2.49141V), sch sigma 1.84mV (n=20, mean
2.49126V); OP-harness latch pex 3/24, sch 4/24 (DC solver
latch class retained from M098 2/80; startup tran above is
the physical check, latch seeds not tran-checked [U]).
Divider 3k resistor: no Pelgrom term in PDK model — scenario
[E]: per-resistor sigma 0.1% -> vout sigma 1.81mV, 0.25% ->
4.51mV, additive to MOS sigma above; attenuator ratio sigma
0.1% -> na/nb 2.7mV. Local matching UNKNOWN until foundry
data / silicon.

## PPA
BG x2 713,763um2 (M136) Idd 257.5uA tt27 dyn (0.85mW);
LDO136 121,657um2 Iq 532uA tt27 il5m. No area/power change
in this slice; fixes above may add Cout/shielding area [E].

## Retained limits
Density fill die-level (BG 48 / LDO 16 items); EM/IR; signoff
RC (lumped C only, no R, anon-anon dropped); assembly routing
/ pad map; POR42 fills+execution; foundry fnoicor query
unsent; LDO board inrush limit; trim register/clockgen not
drawn; PTAT rot90 orientation mismatch not in MC; LDO 3k
matching scenario-only; AFE rail confirmation for LDO
(M135 B135_ISO gate); same-name net audit other blocks.
Production HOLD, no push, AFE not closed, 0 fully qualified.

## Files / rerun
pex_map.py, pex_bg136.spice, pex_ldo136.spice (+ablation cap
files), run_bg139.py, run_bg_dyn2.py, run_ldo139.py,
run_ldo_abl.py, analyze139.py, probe139.py, results.json,
pex_stats.json, decks/, logs/, magic/ (extraction + tcl).
Raw tran CSVs deleted after analysis (regenerable).
Probe: python3 probe139.py (LDO PSRR + as-drawn latch + BG noise).
