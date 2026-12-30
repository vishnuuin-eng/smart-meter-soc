# Mission150 slice A — PGA capacitors optimised + redrawn (GF180MCU)

2026-12-30. Candidate isolated, **no push, production HOLD, BG/LDO untouched,
AFE not closed, 0 fully qualified.** Gates unchanged (gain ±2%, asym ≤0.5%,
fold ≤0.55 µV ss105; ripple/THD/offset have no frozen gate — reported vs base,
no spec relaxed). Labels: [M] measured ngspice/GDS, [E] estimate/method,
[U] unproven/retained.

## 0. Decision

| cap | was (schem / drawn M134) | **chosen** | drawn as |
|---|---|---|---|
| Cfb | 47 pF / 45 pF (3×15) | **20 pF** | 2×10 pF units 50×100 µm, east column, bot `out`/top `inn` |
| Cnb | 10 / 10 pF | **2 pF** | 25×40 µm over RES, bot `vss`/top `nb_cascn` |
| Cbnb | 10 / 10 pF | **2 pF** | 25×40 µm over RES, bot `vss`/top `bnb_cascn` |
| Cmid | 10 pF / **missing** | **10 pF drawn** | 2×5 pF units 62.5×40 µm over RES, bot `vss`/top `mid` |
| Cl | 3 pF / excluded | unchanged | external load fixture in decks only, not a device |

Both Mission149 defects fixed: Cfb 47-vs-45 reconciled to the proven 20 pF
(not 45/47 — see proof; 45 pF also passes, it is simply oversized), and the
missing Cmid 10 pF is now in the layout and in LVS. Corrected schematic:
`pga150_corrected_caps.spice`; as-laid netlist `pga150_augmented.spice`
(M/R device lines byte-identical to M134, only C lines differ — diff checked).

**Why not smaller?** Cfb 15/10 pF and Cnb 1/0.5 pF also pass the ss105 screen
(§2), but they save **zero additional bbox**: cell width is floored by the
RES resistor field east edge (NWELL to x≈238.6) + guard, and the east cap
column at x170 w50 already puts the spine at that floor. Smaller caps would
trade ripple/bias-filter margin for plate-only saving. Cfb20/Cnb2 is the
usable-area optimum, not the plate minimum.

## 1. Area [M, drawn GDS bbox]

| | M134 drawn | Mission150 | saving/ch | saving ×3 |
|---|---|---|---|---|
| bbox | 297.5×340.5 µm | 242.9×341.1 µm | | |
| **bbox area** | **101,294 µm²** | **82,844 µm²** | **18,450 µm² (18.2%)** | **55,350 µm²** |
| cap plate | 32,500 µm² (65 pF) | 17,000 µm² (34 pF) | 15,500 µm² | 46,500 µm² |
| plate vs corrected* | 37,500 µm² (75 pF) | 17,000 µm² | 20,500 µm² | 61,500 µm² |

\* corrected = drawn + missing Cmid plate 5,000 µm²/ch.
Per-cap plate: Cfb 22,500→10,000 (−12,500), Cnb/Cbnb 5,000→1,000 ea
(−4,000 ea), Cmid 0→5,000 (+5,000). Bbox saving exceeds plate saving vs
drawn because shrinking the east column let the spine move 277.5→223.5 µm,
deleting the empty east strip; height grew +0.6 µm (RES bus 10→11 tracks,
`mid` net joins RES strip via Cmid drops). Idd unchanged (anchor
0.362–0.378 mA, PVT ≤0.405 mA) [M]. No-fill drawing:
`~/workspace/pga150_nofill.png` (also `pga150_nofill.png` here), verified
opening. Coverage COMP 29.1 / POLY 17.8 / M4 24.1 / M5 20.8 % [M info150].

## 2. Proof (M139 decks + lumped PEX139 caps [E], only Cfb/Cnb/Cbnb changed,
Cmid=10 pF fixed; staircase deck = −20/0/+20 mV levels, mean last 2 chop
periods; validated vs triplet at ss105 base47: gain +0.878 vs +0.861%,
asym 0.098 vs 0.127% [M])

### Screen ss105@3.0 V [M] (gain err % / asym % / ripple mVpp max / fold µV)
| variant | gain | asym | ripple | fold |
|---|---|---|---|---|
| base47 (old schem) | +0.878† | 0.098† | 19.68 | 0.487‡ |
| base45 (corrected drawn) | +0.902† | 0.114† | 19.51 | 0.486 |
| Cfb45 Cnb2 | +0.774§ | 0.060§ | 19.81 | — |
| Cfb30 Cnb2 | +0.893§ | 0.079§ | 19.88 | 0.481 |
| **Cfb20 Cnb2 chosen** | **+0.901†** | **0.130†** | **20.45** | **0.480** |
| Cfb15 Cnb2 | +0.913§ | 0.092§ | 21.03 | 0.480 |
| Cfb10 Cnb2 | +0.908§ | 0.142§ | 22.75 | 0.482 |
| Cfb20 Cnb1 / Cnb0.5 | +0.913/+0.909§ | 0.107/0.139§ | 20.64/20.68 | 0.480/— |

† long staircase (6 chop periods/level). § short staircase screen
(4 periods/level, gain biased ≈−0.12% vs long — comparative only).
‡ M139/M149. All pass gain/asym/fold gates; ripple rises monotonically as
Cfb shrinks (+4.8% at 20 pF, +16.6% at 10 pF vs base45) — the binding
trade, no frozen ripple gate. Cnb 10→2→0.5 pF is tran/fold-neutral in-deck
(ideal bias sources — real bias-noise filtering need remains [U], §5;
2 pF keeps 4× margin over the 0.5 pF that still passes, at zero bbox cost).
Closed-loop BW (static-plateau AC [E]): 158 kHz base45 → 316 kHz chosen
ss105; fold nevertheless flat/improving (0.486→0.480 µV), confirming M149.

### PVT chosen, tt/ss/ff × −40/27/105 °C @3.3 V [M] — 9/9 PASS
Gain err +0.184% (ff−40) … +1.042% (ss27), asym max 0.114% (ss105),
offset ≤0.41 µV in-ref, ripple ≤28.05 mVpp (ff105; base45 spot checks
tt27/ff−40/ss105 ripple 22.13/23.99/20.86 vs chosen 23.85/26.35/21.84 —
ripple penalty ≈+5–10% PVT, preserved, no gate), Idd 0.366–0.405 mA.
Supply [M]: ss105@3.6 +0.743%/0.032%, ss−40@3.0 +1.132%/0.149%,
tt27@3.0 +0.856%/0.061%, ff−40@3.6 +0.046%/0.073% (ripple 29.30 mVpp max)
— all PASS. Rf recentre still owed (gain centre ≈+0.9% class, unchanged).

### MC mismatch ss105@3.0 V [M]
Chosen n=16 (seeds 15001–15016): gain +0.834…+1.010% **16/16 PASS**,
asym max 0.179% **16/16 PASS**, offset mean −124 µV sd 455 µV in-ref
(no gate; base45 n=8 same seeds sd 464 µV, M139 base47 sd 554 µV — same
family, cap change does not move offset). Fold MC n=16 (seeds 9601–9616,
same as M111/M139): mean 0.490, sd 0.024, **max 0.5399 µV ≤0.55, 16/16
PASS** (M139 base47 max 0.5451 — margin slightly improved, still thin).

### Noise / THD / settling / offset / startup [M, THD = E method]
- Fold nominal: ss105 0.480, tt27 0.314, ss−40 0.274, ff105 0.358 µV
  (base45: 0.486/0.321/0.286/0.359) — chosen ≤ base everywhere.
  In-ref 1–500 Hz noise unchanged (15.572 µV ss105, flicker-dominated).
- THD quasi-static transfer estimate [E] (9-level −20…+20 mV staircase,
  polyfit harmonics at 20 mVpk; no sine-THD deck existed): ss105 chosen
  **−69.65 dB** (0.033%) vs base45 −70.49 dB; tt27 chosen −80.97 dB.
  INL max 0.057 mV chosen vs 0.067 mV base45 ss105. ≈0.8 dB THD-estimate
  penalty at ss105, H2-fit dominated; no THD gate frozen. True dynamic
  sine THD remains [U].
- Settling (chop-period means after 20 mV step) [M]: chosen settles to
  0.5% in 2.44 µs and 0.1% in ≤4.88 µs at **all** PVT corners (ss105
  4.88 µs vs base45 7.32 µs) — smaller Cfb settles faster, no penalty.
- Startup (supply ramp 0→Vdd 10 µs, vin=+20 mV) [M]: ss105@3.0 and
  ff−40@3.3 settle to correct vout (1.288/1.290 V), no overshoot beyond
  final+ripple (peak 1.300/1.307 V), mid peak 1.269/1.281 V — same as
  base45. Cnb 2 pF does not break startup in-deck.

## 3. Layout (reuse gen124/gen134 true fingering/multipliers)

Asserted transform `scripts/make150.py` → `gen150.py`: only cap
plates/placement, spine x, RES bus tracks and names change vs gen134
(diff inspected); every MOS row (shared-diffusion ABBA, dummies, unit
blocks), resistor CC grid and routing rule is identical source. Caps are
unit banks (Cfb 2×10 pF, Cmid 2×5 pF, Cnb/Cbnb matched adjacent pair),
MIM M4 bottom (quiet/driven: out/vss) / FUSETOP+M5 top (sensitive:
inn/mid/nb_cascn), not over the input pair.
- **DRC (KLayout GF180 5LM variant D): geometry 0** [M]; 10 retained
  density/fill-class violations (DCF.1a×4, M1.4–M5.4, MT.3; M134 had 9) —
  fill still owed, routing-before-fill sequence unchanged.
- **LVS deep 5LM vs corrected augmented schematic: netlists match** [M],
  incl. Cmid — schematic↔layout cap discrepancy closed.
- Magic PEX fresh on pga150.gds: 552 caps, 7.91 pF labelled total
  (M139: 553/8.72 pF); inn lumped 680→366 fF, mid 280→376 fF,
  nb_cascn 387→295 fF [M+E lumped]. PEX150 sims [M]: anchor ss105@3.0
  gain +0.894%, asym 0.128%, ripple ≤21.12 mVpp, fold 0.480 µV;
  tt27 +0.725%/0.036%, ss105@3.3 +0.812%/0.117%, ff−40 +0.146%/0.037%
  — all PASS, consistent with PEX139-deck proof.

## 4. Failures / negatives preserved
- Cmid removal FAIL (M149: gain −4.16%, asym 21.4%, ripple ~207–252 mVpp)
  stands — Cmid is functional, now drawn; not re-argued.
- Ripple penalty of smaller Cfb is real (+5% anchor, +5–10% PVT, worst
  29.30 mVpp ff−40@3.6) and fold MC margin remains thin (max 0.5399 vs
  0.55 gate). Gain centre +0.9% class (Rf recentre owed) unchanged.
- Short-staircase screen gain bias ≈−0.12% vs long/triplet — screen table
  labelled, decisions use long-staircase/PVT/MC numbers.
- One PVT batch was killed mid-run (sigterm, CPU contention); missing
  base45-PVT/supply decks rerun as `missing2` — all numbers above are
  from completed decks in `results150.json`/`logs/`.

## 5. Retained [U] / owed
Bias-node noise filtering requirement for Cnb/Cbnb (ideal sources in deck;
2 pF chosen with margin, real bias PSD unmeasured); true PSS/PNoise fold
and dynamic sine THD; signoff RC (extracted R + coupling, unlabelled
nets), density fill, EM/IR on 0.38 µm spine trunks (now 26 tracks);
clockgen/bootstrap drivers/Cl/bias sources excluded as before; MIM
tempco/VCR/matching (ideal caps in decks, `mis_r=0`, R/C mismatch not in
MC); assembly routing between channels (×3 area is block-sum arithmetic).
Production HOLD, candidate isolated, nothing pushed.

## 6. Files / rerun
`REPORT.md`, `results150.json`, `pga150_corrected_caps.spice`,
`gen150.py`, `pga150.gds`, `pga150_augmented.spice`, `info150.json`,
`pga150_nofill.png`, `drc150.log/.lyrdb`, `lvs150.log/.lvsdb`,
`extracted150.cir`, `run_verify150.sh`, `scripts/{make150,sim150,draw150}.py`,
`decks/`+`logs/` (100 decks; raw deleted after parse, regenerable),
`magic_pex150/{run150.tcl,magic150.log,pga150_magic_pex.spice,PGA150.ext}`.
Rerun: `python3 scripts/make150.py`;
`~/workspace/tools/klayout030-venv/bin/python gen150.py`;
`./run_verify150.sh`; Magic per `magic_pex150/run150.tcl`;
`python3 scripts/sim150.py screen2 noise2 noise_mc2 pvt2 supply2 mc2 thd2 startup2 pex150v2`
(supply/base45-PVT subset is stage `missing2` as run);
`~/workspace/tools/klayout030-venv/bin/python scripts/draw150.py`.
