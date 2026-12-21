# C5 OTA/bias layout planning + primitive qualification prep

**Planning only. No layout drawn, no KLayout install, no freeze/A0.**
Extends day2-prep/PHYSICAL_PLAN.md; numbers below are that plan's
[M]/[E] values carried forward, not new measurement.
**Gate area ≠ layout area** in every row.

## 1. Frame [M]
Keepout 1650×200 µm = 0.33 mm² south strip, hard FP + M2/M3 routing
obstructions; SRAM row at y=580 top edge; die 3.3×3.3 mm; logic
1.037 mm²; SRAM 3.109 mm². Strip height 200 µm is binding: block
>~180 µm tall (after guard/rails) must split/rotate [E]. ~550 µm/
channel width ×3 [E]; bandgap+bias+decap share remaining length or
a channel slot [P]. Int1 cap array 154×156 µm = 0.024 mm²/ch [M]
fits height with little margin.

## 2. Area estimates [E — multiplier stated, fit NOT claimed]
Analog layout multiplier 2.5–4× gate area (dummies, guard rings,
routing, well spacing) [E assumption].
| Block | Gate/basis | Layout est. mm² |
|---|---|---|
| 6× OTA F5 | 3,766 µm² gate ea [M] ×2.5–4 ×6 | 0.056–0.090 |
| bias_gen + replica/regulated incr. | 708 µm² gate [M] + options | 0.002–0.020 |
| Bias resistors Rnb140k+Rpb162k | excluded from gate [M]; 350 Ω/sq: 25–50 kµm²; 1k Ω/sq: 4–8 kµm² [E] | 0.004–0.050 — deleted if replica/regulated bias adopted (owner-gated C1) |
| Int1 caps ×3 | 0.024/ch [M] | 0.072 |
| Int2 caps ×3 | scaled unit [E] | 0.018–0.036 |
| Bandgap+reference | single CP004 estimate [E/U] | ~0.075 |
| Comparators ×3 | gate [U] | 0.010–0.020 |
| Switches+level shifters D-27 | not designed [M] | 0.010–0.030 |
| Decap supply+bias local | CP004 ~0.018 [E] + bias decap 1–5 pF/OTA [E] | 0.018–0.030 |
| Routing/guard/separation 20–30% | on subtotal [E] | 0.052–0.097 |
| **Total vs keepout 0.33 [M]** | | **0.31–0.42; mid ~0.36 exceeds** |

Reading [E]: fit plausible, unproven. F5 saves 1,766 µm² gate/OTA
vs candB [M] ≈0.026–0.042 mm² layout/6 OTAs [E] — helps, does not
close uncertainty. Biggest unknowns: bandgap 0.075 (no layout),
resistor type/area, Int2 caps, D-27 switches, routing factor.
Levers (owner-visible): replica bias deletes resistors; cap dummy
ring costs 3.4× vs non-CC [M] (matching vs area); decap sharing;
keepout renegotiation = digital FP change = freeze/A0 impact.

## 3. OTA cell plan (one cell reused ×6) [P]
Device inventory [M decks]: input 130/1.8 m13, fold 110/7.9 m11
(both critical CC pairs, offset σ0.565–0.614 mV class [M]),
cascode 40/4 m4, tail 80/2 m8, mirror src 30/2 m3, mirror cascode
120/4 m12 ratio-critical interdigitated 3:12, bias fold ref 22/7.9
(w=11 m2 — finger-width inconsistency vs 10 µm OTA fingers [M];
unifying = schematic change, re-verify OP, owner-visible).
Rules [P standard practice; GF180 rule specifics U until PDK layout
manual checked]: CC + dummy fingers, same orientation/environment,
centroid axis vs thermal gradient from SRAM/digital north [E];
guard rings, PMOS n-well to AVDD, well separation OTA/comp/bandgap;
triple-well availability [U — check, do not assume]; high-Z nodes
n1/n2 (Cp≈733 fF already [M]) shortest/shielded, no phi crossings —
n1 parasitic increment is first-order (Cs/Cf×0.5 ⇒ 2,836 µV err [M]);
nb/pb star routing shielded + local decap/OTA; output away from
summing nodes; phi orthogonal+shielded, matched load; identical
orientation Int1/Int2 ×3ch for gradient tracking [M CP004].
Atomic-swap constraint: all 6 OTAs + 6 bias_gens swap together;
partial swap FAIL measured (X1/X2 [M Day-2]); bandgap bias_gen_lp
excluded.

## 4. Primitive qualification prep (before any block layout)
Existing [M]: cap-array CC DRC0/LVS/PEX nominal CP003–CP005 (ratio
1.99911 PEX fringe, nominal only, NOT mismatch qual); ppolyf_u
4×114 µm primitive DRC0/LVS/PEX PASS; Magic 8.3.715 qualified.
Gaps [M/U]: ppolyf_u_1k primitive NOT qualified; Int2 unit cap needs
PCell regen (do not hand-scale); dummy-ring tie mesh resistance
unextracted; PNP CC array not drawn; resistor min-width/VC/TC/
matching rules [U]; KLayout foundry-deck DRC BLOCKED (install
owner-gated) ⇒ Magic DRC ≠ foundry signoff, label as such.
Prep checklist [P]: (1) qualify_env gate; (2) primitive list with
pos/neg DRC tests; (3) ppolyf_u_1k + folded resistor primitive;
(4) Int2 unit cap; (5) PNP unit + dummy ring; (6) MOS matched-array
template (10 µm finger); (7) PEX acceptance template: n1 ΔCp,
cap ratio, strap R, nb routing R/C reported explicitly.

## 5. Execution sequence when owner opens gate [P, each DRC/LVS/PEX-gated]
Primitive re-qual → OTA cell (extracted re-sim vs F5 acceptance:
SC ≤500 µV, PM ≥28°, SNDR-est., offset MC w/ parasitics) →
bias_gen (+chosen bias option) → cap arrays → comparator/bandgap/
switches (D-27 critical path) → AFE assembly in strip + extracted
3ch sim + EM/IR analog rails → chip macro integration (blocked
today D-02/D-05/D-11 class [M]). Effort/CPA unknown; budget each
step at gate opening. **Gate ≠ layout ≠ signoff**: F5 adoption
authorises schematic freeze only.
