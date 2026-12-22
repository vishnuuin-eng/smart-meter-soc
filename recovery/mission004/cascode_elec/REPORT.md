# Mission004 Phase C — Electrical cascode 1:4 NMOS mirror (GF180MCU, prelayout)

Reuse: mission003/mirror_elec PDK/models/deck style (`nfet_03v3`,
`~/workspace/pdk/gf180mcuD/libs.tech/ngspice/{design,sm141064}.ngspice`, ngspice-42
`~/workspace/tools/ngspice/bin/ngspice`). Unit sizing from mission003 LUT (Vov_tt≈220 mV
so Vov@125 °C ≤300 mV). No push/ZIP, no edits outside this directory.

**Targets (not relaxed):** Iref=100 µA, Iout=400 µA @ Vout=1.65 V, |err|≤2 %,
Rout≥500 kΩ, Vov (bottom and cascode) ≤300 mV, compliance reported two ways:
comp98 = lowest Vout with Iout≥98 % of Iout@1.65 V (interp), and compSat ≈
Vmid,out+Vov,cas (both devices saturated; Rout collapses below this even if
current still looks right). Rout = ±250 mV secant about 1.65 V, cross-checked
with ±25 mV derivative (agree ≤2 % except std-cascode where dI is ~nA and the
25 mV derivative is print-resolution limited, marked n/r; gm_c/(gds_c·gds_b)
lower bound in results.json). Output = 4 units in every candidate.

**Budget: 78/79 ngspice decks cumulative**, counting a crashed first run (6),
a wide-swing topology bug (bottom gates diode-tied instead of tied to ref top
node → cascode ref off, err −88…−95 %; fixed, decks overwritten, failure
preserved here in text) and a crashed env print (3 decks reused from logs).
67 deck files / 67 logs retained (some overwritten by reruns).

## Topologies
- **Simple:** diode ref, output 4×.
- **Standard cascode:** diode stack ref (cas gate = top node ≈2.10 V — body
  effect on cascode, Vth,cas≈0.97 V), bottom gate = mid-ref. No extra branch.
- **Wide-swing (low-V cascode):** bottom gates = ref top node (Vgs,b≈Vth+Vov),
  cascode gates = Vb from a real generator branch: diode device W=unit/4
  carrying 100 µA → Vb≈Vth+2Vov (1.15–1.21 V measured). Extra 100 µA branch
  (+20 % over ref+out 500 µA) and generator area counted in gate area.

## Candidates (tt, 27 °C, VDD 3.3 V) — Pareto
| Cand | L µm | Wunit µm (fingers) | Wcas,unit | gate area µm² | err % | Rout kΩ | Rout ±25mV kΩ | Vov b/c mV | comp98 V | compSat V | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S_L1 | 1.0 | 24 (3x8) | — | 120 | +2.00 | 118 | 119 | 218/0 | 0.78 | — | FAIL |
| S_L2 | 2.0 | 50 (5x10) | — | 500 | +1.13 | 179 | 181 | 223/0 | 0.46 | — | FAIL |
| S_L4 | 4.0 | 110 (11x10) | — | 2200 | +0.80 | 256 | 258 | 219/0 | 0.28 | — | FAIL |
| C_L0p5 | 0.5 | 12 (2x6) | 12 | 60 | -0.00 | 5263 | 5556 | 210/213 | 0.68 | 1.13 | PASS |
| C_L1 | 1.0 | 24 (3x8) | 24 | 240 | +0.30 | 33333 | 50000 | 218/218 | 0.40 | 1.12 | PASS |
| C_L1p5 | 1.5 | 36 (4x9) | 36 | 540 | +0.12 | 55556 | n/r | 224/223 | 0.34 | 1.12 | PASS |
| C_L2 | 2.0 | 50 (5x10) | 50 | 1000 | -0.00 | 83333 | 50000 | 223/221 | 0.30 | 1.11 | PASS |
| WS_L0p5 | 0.5 | 12 (2x6) | 12 | 62 | +0.82 | 401 | 403 | 229/208 | 0.45 | 0.42 | FAIL |
| WS_L1 | 1.0 | 24 (3x8) | 24 | 246 | +0.56 | 855 | 862 | 231/216 | 0.39 | 0.41 | PASS |
| WS_L1_cas2x | 1.0 | 24 (3x8) | 48 | 368 | +0.51 | 928 | 943 | 230/138 | 0.34 | 0.34 | PASS |
| WS_L1p5 | 1.5 | 36 (4x9) | 36 | 554 | +0.30 | 1142 | 1163 | 234/222 | 0.38 | 0.42 | PASS |
| WS_L1p5_W40 | 1.5 | 40 (4x10) | 40 | 615 | +0.20 | 1068 | 1087 | 221/208 | 0.36 | 0.39 | PASS |
| WS_L2 | 2.0 | 50 (5x10) | 50 | 1025 | +0.13 | 1558 | 1562 | 231/221 | 0.36 | 0.41 | PASS |
Reading the Pareto:
- **Simple fails Rout at every L** (118–256 kΩ; mission003 bound ≈379 kΩ max
  at L8/400 µA). Cascode is mandatory for 500 kΩ @400 µA. Failure preserved.
- **Standard cascode** passes err/Rout/Vov even at L0.5 (60 µm², Rout 5.3 MΩ)
  but compSat≈1.12 V and ref top node 2.10 V (only 0.90 V headroom for the
  Iref source at VDD=3.0 V). Its comp98 (0.30–0.68 V) is misleading: below
  ~1.12 V the cascode is in triode and Rout is no longer the MΩ value, the
  bottom device alone holds the current. Use only if Vout≥1.2 V guaranteed.
- **Wide-swing** Rout is finite and honest (bottom Vds≈0.19 V, edge of
  saturation): L0.5 fails Rout (401 kΩ), L≥1 passes with compSat≈0.41 V.
  cas2x (cascode W doubled) buys compSat 0.34 V at +50 % area vs WS_L1.
- Area vs mismatch (below) is the real trade: WS_L1 246 µm² vs WS_L1.5 554 µm².

## PVT env (err % / Rout kΩ / Vov b/c mV / comp98 V) — all PASS targets
WS_L1p5 (W36): ss +0.27/1190/245/232/0.38 · ff +0.34/1109/224/212/0.37 ·
−40 °C +0.41/1000/193/182/≤0.30 · 85 °C +0.24/1241/271/256/0.42 ·
125 °C +0.20/1295/**295**/280/0.47 · VDD 3.0/3.6 (ideal Iref) identical to tt
(mirror ratio supply-independent; supply sensitivity lives in Iref generator).
Vov@125 °C margin only 5 mV at W36 → W40 variant verified (below).
C_L1 comparator: ss +0.31/26316/229/231/0.45 · ff +0.29/35714/208/207/0.38 ·
−40 °C +0.65/33333/179/182/0.41 · 125 °C −0.05/33333/274/272/0.44 ·
VDD3.0 = tt. (Std-cascode Rout values are secant-limited lower bounds in
effect; dI over ±250 mV is ~15 nA.)
- **Rref supply check** (WS_L1p5, Rref=23.89 kΩ sized 100 µA@3.3 V, VDD=3.0):
  Iref falls to 88.3 µA, Iout=354.0 µA, **ratio err +0.23 %** — ratio holds,
  absolute current tracks the reference generator, as in mission003.
- **Vb-generator sensitivity** (WS_L1p5, Igen 100→75 µA, Vb 1.164→1.093 V):
  err +0.49 %, **Rout 1142→516 kΩ** (still ≥500, margin thin), comp98 0.37 V.
  Generator current accuracy is a Rout risk; do not starve the generator.

## Mismatch (model `sw_stat_mismatch=1`, global off, unseeded agauss, @1.65 V)
| Cand | n | mean µA | σ % | min–max µA | within ±2 % | mean+3σ err % |
|---|---|---|---|---|---|---|
| WS_L1p5 | 12 | 400.72 | 0.43 | 398.67–404.28 | 12/12 | ≈+1.46 |
| WS_L1 | 8 | 402.75 | 0.53 | 399.13–405.37 | 8/8 | ≈+2.29 |
| C_L0p5 | 12 | 400.09 | 1.58 | 390.44–412.65 | 9/12 | ≈+4.78 |
Small-n σ (relative uncertainty ~20–25 %). σ scales ~1/√(WL) as expected
(unit WL 6→24→54 µm²: 1.58→0.53→0.43 %). Per-die |err|≤2 % is credible at
WS_L1.5 (mean+3σ≈1.5 %), marginal at WS_L1, not credible at L0.5 despite its
tt pass. Cascode-device mismatch is second-order (degenerated by bottom ro);
bottom pair dominates — layout matching effort goes there first.

## Selected for layout: WS_L1p5_W40 (wide-swing, L=1.5 µm)
Verified tt + 125 °C (other PVT/MC from W36 sibling, conservative for mismatch
since WL is larger; rerun full PVT/MC on exact W40 before freeze):
tt err **+0.20 %**, Rout **1068 kΩ**, Vov b/c 221/208 mV, Vb=1.136 V,
comp98 **0.36 V**, compSat 0.39 V; 125 °C err +0.20 %, Rout 1220 kΩ,
Vov b/c **278/263 mV** (22 mV margin), comp98 0.45 V. Gate area 615 µm²
incl. generator; extra generator branch 100 µA.
- **Unit cell:** bottom unit W=40 µm = 4 fingers × 10 µm, L=1.5 µm;
  cascode unit identical 4×10 µm / L=1.5 µm. Ref = 1 unit, output = 4 units
  (bottom array 5 units, cascode array 5 units, common-centroid/interdigitated
  with dummies in layout phase — not yet laid out, no DRC/LVS/PEX claim).
- **Generator:** diode device W=10 µm (1×10), L=1.5 µm, 100 µA branch;
  keep generator current accurate (Rout sensitivity above); consider sharing
  one Vb generator across mirror instances to amortize the 100 µA.
- Runner-up compact: WS_L1 (246 µm², err +0.56 %, Rout 855 kΩ, comp98 0.39 V)
  if area dominates and ±2 % is a mean/trimmed spec, not per-die.
- Std-cascode C_L1 (240 µm²) only if Vout≥1.2 V and ref headroom allow.

## Limits / next
Prelayout only. Bottom devices sit at Vds≈0.19 V (edge of saturation) in
wide-swing — Rout/err are Vb-sensitive as measured; post-layout PEX (mid-node
parasitics, Vb routing) and exact-W40 PVT+MC (n≥30) required before freeze.
No startup/transient, noise, or PSRR claim. Files: `run_all.py` (candidate
defs + first pass), `run_phase2.py` (WS fix), `run_phase3.py` (PVT/MC),
`run_phase4.py` (W40), `decks/*.spice`, `data/*.log`, `results.json`.
