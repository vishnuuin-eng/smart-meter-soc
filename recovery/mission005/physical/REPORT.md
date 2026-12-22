# Mission005 P2/P3 physical — KLayout DRC + R-PEX + two-row layout

**Verdict: CONDITIONAL_PASS for P2/P3 scope. Tools restored (KLayout
0.28.16, Magic 8.3.715 — no installs). Foundry-deck full signoff still
BLOCKED (deck/tool API mismatch, reproduced on minimal case), but BEOL+via
subsets now run to completion: single-row cascode FAILS them (995 items),
new two-row layout PASSES them (0 items, exit 0). extresist R-PEX now runs
on both layouts. Two-row: 3,560 µm² (−20.0% vs 4,449), Magic DRC 0,
LVS PASS unique, cap-PEX 271 fF, R-PEX err +0.297%, Rout 1,066 kΩ.
No push/ZIP; work only in `mission005/physical/`.**

Base: `mission004/layout` (single-row ws cascode 1:4, 4,449 µm²) +
`mission004/physical` REPORTs. Conditions tt/27 °C, Iref=Igen=100 µA,
Vout=1.65 V throughout.

## 1. KLayout foundry DRC — BLOCKED full, subsets completed

Identity (`logs/identity.log`): KLayout **0.28.16** `/usr/bin/klayout`;
deck `gf180mcuD/.../drc/gf180mcu.drc` sha256 `a2c8ad1d…caf7c1` (unchanged
from mission004). Bounded retries (threads=1):

| Run | Result |
|---|---|
| minimal GDS (1×1 µm, `work/minimal.gds`) deep | exit 1 `Heap lost: DeepShapeStore…Region::edges` at V1.1 — layout-independent |
| minimal flat `all,-antenna` | exit 1 `undefined method interacting for EdgePairs` at cup/CUP.2 |
| cascode flat `all,-antenna` | 69 decks complete, **0 items**, then same cup crash (deck 70) |
| cascode tiling `all,-antenna` | 74 decks, 6 items (M1.4/M2.4/M3.4/M4.4/M5.4/MT.3 density-area ×1), crash `size_inside` at df_13_lv |
| exclusion loop (8 attempts, `work/kl_excl_hist.json`) | further crashes: `size_inside` (comp/df_13_lv, nplus), `nets: No netlist extractor` (dnwell/ldnmos/ldpmos/lvpwell/nat, flat mode) — excluding core FEOL decks destroys coverage, stopped |
| cascode flat `via` | **exit 0, 45 decks, 0 items** |
| cascode flat `beol,-antenna,-cup` | 68 decks, **995 items: M1.2a ×765, M2.2a ×230**, crash at mslot6 (`RdbCategory::each_sub_category`) |
| cascode flat `feol,-antenna` | 18 decks, 0 items, crash `size_inside` df_13_lv |
| single bare PCell flat `beol,-antenna,-cup` | **exit 0, 0 items** — PCell itself is foundry-clean |

Classification: **BLOCKED_KLAYOUT_DECK_TOOL_MISMATCH** for full signoff
(deep Heap-lost, antenna `evaluate_nets` undefined in deck tree, cup
`interacting`, FEOL `size_inside`/`nets` on 0.28.16). Not a pass.
New real finding: single-row layout has genuine foundry spacing
violations Magic DRC missed — M1.2a (min M1 spacing 0.23 µm) ×765 and
M2.2a (0.28 µm) ×230, from stub pads 0.15–0.20 µm from gate/guard
straps and strap ends 0.085–0.115 µm from PCell gate-frame strips.
Unblock = owner-approved install of deck-supported KLayout (≥0.30.x
per deck README), then deep+antenna full run.

## 2. Resistance-aware PEX (extresist) — now runs

Magic restored; key was `extresist all` + `ext2spice extresist on`
(thresholds 0). Single-row (`work/rpex.tcl`, `work/r_pex.spice`):

| Model | IOUT | Err | Rout deriv/secant |
|---|---|---|---|
| schematic | 400.785 µA | +0.196% | 1081 / 1071 kΩ |
| cap-only PEX (13 caps, 318.5 fF) | 400.785 µA | +0.196% | 1081 / 1071 kΩ |
| **R-PEX (353 R, 22 caps)** | **399.968 µA** | **−0.008%** | **1101 / 1091 kΩ** |

Routing R shifts err by **−0.204 pp** (source/mid-node degeneration,
Vb 1.136→1.146 V, Vtop 0.897→0.905 V) — larger than mission004's
analytic −0.024 pp bound for the simple mirror, and it happens to
cancel the device-λ error at this bias point; do not read −0.008% as
guaranteed accuracy (single tt point, R is layout/bias specific).
Largest extracted R (35.7 kΩ) are on dummy/body VSS paths with no DC
current — not signal-path. Cap total in R deck is distributed
(22 caps), not directly comparable to lumped 318.5 fF.

## 3. Compact two-row layout (`src/gen_tworow.py`, `results/tworow/`)

23 cols × 2 rows, pitch 4.6 µm, row0 normal + row1 `upsidedown`
(flipped), shared 6-bus metal3 stack between rows, row1 stubs on
metal4 (same-x metal2 tracks would short row0 stubs — first attempt
LVS-failed exactly that way, all nets VB). Rotational pair symmetry:
slot (col,row) ↔ (22−col,1−row) same type ⇒ BR/BO/CR/CO centroid
exactly (52.3, 16.0) µm for all; GEN centre row0, extra centre dummy
row1 (D=5, 46 devices). Spacing-fixed straps/pads (shortened straps,
offset drain/source pads, merged gate/guard frames) iterated against
foundry BEOL deck: M1.2a 437→92→69→23→0.

| Check | Single-row (mission004) | Two-row (mission005) |
|---|---|---|
| Bbox / area | 227×19.6 µm / **4,449 µm²** | 108.2×32.9 µm / **3,560 µm² (−20.0%)** |
| Magic DRC hier+flat | 0 / 0 | **0 / 0** |
| netgen LVS | PASS unique (45 dev) | **PASS unique (46 dev)** |
| KLayout flat `via` | exit 0, 0 items | **exit 0, 0 items** |
| KLayout flat `beol,-antenna,-cup` | 995 items (M1.2a 765, M2.2a 230) | **exit 0, 69 decks, 0 items** |
| KLayout flat `all,-antenna` | 69 decks 0 items, cup crash | 69 decks 0 items, cup crash |
| KLayout flat `feol,-antenna` | 18 decks 0, df_13_lv crash | 18 decks 0, df_13_lv crash |
| Cap-PEX total | 318.5 fF (MIDO–VSS 51.2) | **271.3 fF** (MIDO–VSS 57.1, MIDR–VSS 25.0) |
| Post-layout cap err/Rout | +0.196% / 1081 kΩ | +0.196% / 1081 kΩ (identical, DC) |
| Post-layout R-PEX (254 R) | −0.008% / 1101 kΩ | **+0.297% / 1066 kΩ** (secant 1057) |

Matching: exact common centroid both layouts (two-row also exact in y
for active types); two-row bus length halves (108 vs 227 µm) but
MIDO–VSS cap rises (metal4 stub crossings) — mid-node dynamics still
unqualified. R-PEX err sign differs between layouts (+0.297% vs
−0.008%): routing-R ratio error is ~±0.2 pp class, inside |err|≤2%
and Rout≥500 kΩ with large margin at tt, but it is a real layout-
dependent term the cap-only flow hid.

## Limits / honest BLOCKED states

- **Foundry DRC signoff BLOCKED**: antenna, cup, FEOL comp/density,
  deep-mode connectivity never completed on KLayout 0.28.16; BEOL+via
  clean ≠ signoff. Density rules (M*.4) only seen in tiling run.
- Single tt/27 °C post-layout point; no PVT/MC post-layout for either
  layout; R-PEX is Magic extresist (lumped network), not field solver.
- Two-row pitch 4.6 µm not pushed tighter; area still bus/strap
  dominated vs 615 µm² gate area. GEN centroid y offset (single
  device) and D=5 asymmetry retained.
- No production adoption/freeze implication; candidate comparison only.

## Files

- `REPORT.md`, `results.json` (this dir)
- `src/gen_tworow.py` (generator, pitch arg), `src/sim.py` (schem/cap/R sim)
- `results/tworow/` GDS (`ws_cascode_2row.gds` sha256 `22428659…0864c`,
  also copied to `results/`), mag, LVS/PEX spice, lyrdb, `s2_sim.json`,
  `model_2row.json`
- `work/` single-row GDS/mag copy, `r_pex.spice`/`caponly_pex.spice`,
  `s1_sim.json`, minimal GDS, lyrdb set, `kl_excl_hist.json`
- `logs/` identity + all KLayout/Magic logs
