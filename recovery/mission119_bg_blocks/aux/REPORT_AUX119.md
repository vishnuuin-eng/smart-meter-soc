# Mission119 block 1/3 — BG119_AUX layout compaction (layout-agent plan + result)

Production HOLD. No push. Owner direction: Mission118 AUX layout looked
odd with lots of room; complete blocks one by one, compact and proper.
This block: startup + servo chop + MIM caps + Xmvbn + XRseed2 + clamp,
same circuit as BG118_AUX.

## Result

| | Mission118 | Mission119 | change |
|---|---|---|---|
| bbox (µm) | 280.8 × 255.2 | **266.0 × 202.4** | −14.8 / −52.8 |
| area (µm²) | 71,660 | **53,838** | **−17,822 (−24.9%)** |
| aspect ratio | 1.10 | **1.31** | see AR justification |
| routing channels | 4 (15+15+8+8 = 46 bus lines @1.0 pitch) | 2 (22+11 = 33 lines @0.9 pitch) | −13 lines |
| resistor row pitch | 3.6 µm | 2.3 µm | band 43.2→27.6 µm |
| cap gaps | 7.2 µm | 2.5 µm | |
| MOS group gaps | ~8 µm | 3.5–5 µm (well-spacing limited) | |
| DRC density violations | 11 | 9 | geometry 0 both |

Devices are **identical** to Mission118: augmented device lines diff
clean (61 = 38 active + 23 dummy), same W/L, same finger counts and
unit fingers, same resistor segment lengths/counts, same cap plate
sizes. Compaction is placement/routing only — no device resize, no
matching change. Drawing (no fills, actual GDS shapes):
`bg119_aux_nofill.png/.svg`, PNG also at `~/workspace/bg119_aux_nofill.png`
(798×607 px, verified on disk).

## Where the room was (Mission118 audit)

1. **Four full-width routing channels** (one per band) = 46 M3 bus
   lines; adjacent bands shared most nets, so two channels were
   largely duplicate height (~26 µm of channel + band gaps).
2. **Resistor serpentine pitch 3.6 µm** for W=1 poly (poly gap 2.6 µm):
   resistor band 43.2 µm tall, seed blocks 25.2 µm.
3. **Cap gaps 7.2 µm** and 10 µm left margin; guard frame 6 µm beyond
   content on right/top.
4. **Band gaps 6–15 µm** between MOS/resistor/cap bands, incl. a
   separate cap channel + tab gap stacked on the resistor channel.
5. **Well boxes sized to row Wmax**, not group Wmax (PMOS nwell top
   4 µm above its own devices in a W=5 row).
6. Group gaps ~8 µm where 3.5–5 µm satisfies well/implant spacing.

## Layout-agent plan (as executed)

### Sizing table (preserved exactly from Mission118 / bg111 defaults)

| device | type | W/L (µm) | fingers/unit | role |
|---|---|---|---|---|
| chb1–4 | nfet | 10/0.5 | 2×5 | branch chop switches |
| chi1n–4n | nfet | 1/0.5 | 1×1 | input TG NMOS |
| chd1/2 | nfet | 0.5/0.5 | 1×0.5 | chop dummy switches |
| chi1p–4p | pfet | 2/0.5 | 1×2 | input TG PMOS |
| mvbn | nfet | 0.5/30 | 1×0.5 | vbc bias device |
| sdet | nfet | 20/1 | 4×5 | startup detector |
| seedd | nfet | 10/1 | 2×5 | seed diode device (bulk vss as laid, retained) |
| invn/invp | n/p | 1/1, 2/1 | 1 | st→stb inverter |
| clamp1/2 | pfet | 0.5/1 | 1×0.5 | pg clamp (clm node) |
| seedA/B/C | pfet | 4/1 | 2×2 each, separate wells (bulk=seed node) | seed switches |
| sup | pfet | 0.5/20 | 1×0.5 | st pull-up |
| sseed | nfet | 0.5/8 | 1×0.5 | seedm pull-down |
| RseedA/B | ppolyf_u_3k | L125 W1 (5×25) | 375 kΩ | seed feed nt1/nt2 |
| RseedC | ppolyf_u_3k | L375 W1 (10×37.5) | 1.125 MΩ | seed feed vref |
| Rseedpg | ppolyf_u_3k | L1000 W1 (2 halves 10×50, rpgm join) | 3 MΩ | pg→seedp |
| Rseed2 | ppolyf_u_3k | L345 W1 (10×34.5) | 1.035 MΩ | vref→nt1 |
| Rddet | ppolyf_u_3k | L10 W1 | 30 kΩ | ddet pull-down |
| Cnt1/Cnt2 | MIM 2fF/µm² | 100×100 | 20 pF ea | nt1/nt2–vss (matched pair) |
| Cvref | MIM | 50×70 | 7 pF | vref–vss |
| Cpg | MIM | 50×30 | 3 pF | pg–vdd |
| Cnb / Cst | MIM | 100×5 / 25×5 | 1 / 0.25 pF | nb–vss / st–vss |

### Matching / common-centroid / dummy / guard plan

- **Chop input TG**: NMOS row mirrored about array centre
  (chi1,chi2 | chd1,chd2 schematic dummies at centre | chi4,chi3),
  PMOS row same mirror; edge dummies both ends. Branch chop row:
  dummy–chb1–chb2–dummy–dummy–chb4–chb3–dummy (centroid-symmetric
  pairs chb1/chb3, chb2/chb4 about centre). No change from 118.
- **Cnt1/Cnt2 matched pair**: identical 100×100 plates, same
  orientation, side by side with 2.5 µm gap, symmetric tabs; not
  split into unit array (would change device count vs schematic and
  MIMTM.8b 10,000 µm² max is met exactly). Retained limit, as 118.
- **Resistors**: every serpentine has dummy rows top+bottom tied vss
  (same segment length as active), Rseedpg two identical halves
  adjacent; seedC/seed2 same row count/orientation. Pitch tightened
  3.6→2.3 µm uniformly — dummy environment preserved.
- **Long-L devices** (mvbn L30, sup L20, sseed L8): single active
  finger flanked by identical dummy fingers both sides.
- **PMOS bulk groups**: seedA/seedB/seedC/clm each own nwell
  (bulk = own node), nwell spacing ≥1.45 µm (NW.2b 1.4 rule);
  group gaps set by this, not by eye — PMOS1/SUP/SSEED x positions
  were moved after LVS showed clm nwell overlapping SUP nwell.
- **Guard**: continuous vss substrate guard ring (COMP+PPLUS+M1,
  contacts every 6 µm) around whole cell, tied to vss trunk;
  tap rows in every MOS group (bulk taps at group left, M1 strap).
- No common-centroid claim beyond the chop mirror above; startup/
  clamp devices are non-matched logic/bias, placed for signal flow.

### Signal-flow floorplan sketch + aspect-ratio justification

```
 y202 ┌──────────────┬──────────────┬─────────┐
      │ Cnt1 20pF    │ Cnt2 20pF    │ Cvref   │  caps (M3/M4 MIM)
      │ 100x100      │ 100x100      │ 50x70   │
 y99  ├──────┬───────┴──┬───────────┤         │
      │ Cnb  │ Cst      │  (fill)   │ Cpg     │  small-cap strip
 y89  ├──────┴──────────┴───────────┴─────────┤
      │ RC channel: 11 M3 buses @0.9         │  R-only|shared|cap-only
 y76  ├────────┬────────┬───────┬──────┬──────┤
      │RseedpgA│RseedpgB│RseedC │Rseed2│(fill)│  resistors 27.6 tall
 y48  ├────────┴───┬────┴───┬───┴──────┴──┐   │
      │ NMOS1 PMOS1│ SUP    │ SSEED │RseedA │  startup MOS row
 y40  ├────────────┴────────┴───────┴───────┤
      │ AB channel: 22 M3 buses @0.9        │  A-only|shared|B-only
 y16  ├──────┬─────┬─────┬────────┬────┬────┤
      │ CHB  │CHIN │CHIP │ MVBN   │RsdB│Rdd │  chop row
 y6   └──────┴─────┴─────┴────────┴────┴────┘  pins: M4 trunk ends, bottom
        M4 spine: 18 trunks x130–149.8 (centre), pins at bottom edge
```
Signal flow bottom→top: chop switches (gsin/snd/ssc in at bottom
pins) → startup MOS → seed resistors → caps on nt/vref/pg. Spine
trunks run centre, terminate below cap zone (never cross M4 cap
top plates). Width is cap-driven: Cnt pair + right cap column =
258.6 µm of content; height is stack-driven. AR 1.31 is the
consequence of preserving cap plate shapes: reshaping Cnt to
80×125 pair + right column gives ~230×232 (AR ~1.0) but area
~53.4k — no area gain, worse cap matching environment (taller
plates, tab asymmetry) and narrower MOS/resistor rows forcing
extra channel height. Wider/shorter Cnt (110×91) pushes width
past 285 for <2 µm height saving. Chosen shape minimises area at
fixed device geometry; AR 1.31 also tiles better beside the BG
core than a square AUX (core is wide). Alternatives rejected:
2D cap/device interleaving (caps beside MOS rows) — M3 buses would
cross cap bottom plates / M4 trunks cross top plates, and stub
crossing risk over device rows; estimated gain <5% for large
LVS/antenna risk. Splitting W=5 fingers to W=2.5 to lower MOS
rows — changes unit finger/matching, rejected by preserve rule.

### Routing channel plan

- Two merged M3 channels replace four: **AB channel** between chop
  row (below) and startup row (above), bus order A-only bottom /
  shared middle / B-only top so same-x A/B M2 stubs are disjoint;
  **RC channel** between resistors (below) and caps (above),
  R-only / shared / cap-only. pg/vref startup terminals route up
  through the resistor band to RC (nets already there, saves
  2 AB bus lines). Bus pitch 0.9 µm (0.6 wire + 0.3 space ≥ M3.2a
  0.28), stub assignment by DFS with M2-spacing / via1 / via2 /
  jog-crossing avoidance (local jogs ≤2.8 µm only — an early
  version allowed far same-net jogs and shorted pg/vdd/vref/vss;
  caught by LVS, fixed, regression is the LVS pass below).
- M4 spine: 18 trunks @1.1 pitch, x130.0–149.8, interval-coloured,
  pins labelled at bottom ends inside guard ring (same pin set/order
  class as 118; top-level escape is integration work, retained).

### Density check

Coverage: COMP 3.60%, POLY 5.78%, M1 4.12%, M2 2.29%, M3 54.11%,
M4 48.63% (cap plates dominate M3/M4; all up from 118 due to
smaller bbox). Foundry density violations 9 (DCF.1a ×4, DCF.1b,
M1.4, M2.4, PL.8, V3.4a) — fill not drawn in this sub-block, as
118. Fill plan at integration: quadrant right of Rseed2
(x≈228–262, y≈53–88) and strip above Cst are the natural M1/M2/
poly fill zones; cap zone needs no M3/M4 fill. Max poly/diffusion
density checked via coverage above — no density-max violation in
DRC output.

## Verification (separate verdicts)

- **KLayout foundry DRC** (gf180mcu.drc, 4LM, mim_option=B,
  metal_top=11K): **geometry violations 0**; 9 density/fill only
  (`drc_aux.log`, `drc_aux.lyrdb`).
- **KLayout LVS** (gf180mcu.lvs, 4LM/B/11K, poly_res=3k, mim_cap=2,
  combine, top_lvl_pins) vs `bg119_aux_augmented.spice`:
  **"Congratulations! Netlists match."** (`lvs_aux.log`,
  `extracted_aux.cir`). Extracted caps exact 1/0.25/3/20/20/7 pF;
  resistors exact incl. Rseedpg L=1000 W=1 through rpgm.
- **Magic DRC**: attempted, **no verdict** — magic 8.3.105 segfaults
  reading the GDS, and segfaults identically on the Mission118 GDS
  as control (environment/tool failure, `magic_drc.log` +
  `magic_drc_raw.log`). Not claimed as pass.
- **PEX**: Magic ext2spice unavailable (same segfault), so per-net
  wire-cap extraction from generator geometry with GF180 Magic
  extract-tech coefficients (Mission034 method): **26 lumped net
  caps, total 938.6 fF** (`PEX_AUX119.md`, `pex_caps.spice`,
  `pex119_aux.py`). Largest: vss 195.3, vdd 95.4, vref 65.6,
  nt1 49.8, pg 47.3 fF. Lower bound: M1, cap plates, junction/
  gate cap and inter-net coupling excluded. Not signoff RC PEX.
- **Post-layout sim** (ngspice, GF180 typical 27 °C, augmented
  as-laid devices; schematic vs +PEX caps, `sim119_aux.py`,
  `sim119_schematic.log`, `sim119_pex.log`): AUX alone, vdd ramp
  0→3.3 V/10 µs, chop 100 kHz, gsin 0.65/0.75 V. Startup trips
  (st 0.97→0.66 V, stb 3.24→3.30 V, seed switches off), vref
  seed-charges to 0.73 V max / 0.693 V final (no BG core attached —
  not regulation), nt1 final 0.651 V (chopped to gsin1), pg clamp
  0.354 V, vbc 0.226 V at 1 µA load, Idd 6.5 µA final. PEX run
  matches schematic within ~1% on all measured nodes (st final
  0.612 vs 0.661 V is the largest shift; no functional change).
  NOT run: PVT/MC, BG-core-closed loop, charge-injection/offset
  quantification, antenna beyond foundry DRC, EM/IR.
- Probe (stdlib only): `python3 probe119_aux.py`.

Stack note retained from 118: 4LM + poly_res=3k settings because
5LM/1k cannot extract M3/M4 MIM or ppolyf_u_3k; if final chip stack
is 5LM, caps move to M4/M5 — integration decision for parent/owner.

## Retained limits

- Xseedd bulk vss as laid (schematic seedm), as 118; body-effect
  not re-simulated.
- Cnt pair single plates, no dummy cap ring, MIMTM.8b at limit.
- Density/fill 9 not closed; fill zones identified above.
- PEX is wire-cap estimate, not field-solver RC; Magic broken in
  this environment (control-verified).
- Pins are trunk-end M4 labels inside guard ring; integration with
  BG core / pin escape not done. Quadrant right of Rseed2 is
  intentional fill/separation space, not device area.

## Files

`gen119_aux.py` (generator, adapted from gen118_aux.py),
`draw119_aux.py`, `bg119_aux.gds`, `bg119_aux_augmented.spice`,
`extracted_aux.cir`, `info119_aux.json`, `drc_aux.log/.lyrdb`,
`lvs_aux.log/.lvsdb`, `magic_drc.log`, `magic_drc_raw.log`,
`magic_drc.tcl`, `bg119_aux_nofill.png/.svg`, `pex119_aux.py`,
`PEX_AUX119.md`, `pex_caps.spice`, `sim119_aux.py`,
`sim119_schematic.spice/.log`, `sim119_pex.spice/.log`,
`probe119_aux.py`, this report.
Rerun: klayout venv python gen119_aux.py; DRC/LVS commands as in
118 report with BG119_AUX/bg119 names; python3 pex119_aux.py;
python3 sim119_aux.py; draw119_aux.py with klayout venv python.
