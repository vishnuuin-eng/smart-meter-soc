# Primitive qualification checklist + pos/neg DRC test matrix

**Offline prep only. No layout drawn, no KLayout install, no DRC/LVS/PEX
run in this slice.** Context: smart `a0eaeda`, AEIC `6daca23` (per task);
REG248 / AZ60 / blind18 proposals **NOT approved** — nothing here spends
live budget. Sources: `../continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`,
`../continuous-next-physical/PHYSICAL_CONSTRAINTS_AEIC.md`,
`../continuous-c7c8/IP_BACKLOG.md`. Labels [M]/[E]/[P]/[U] as in sources.

**Why negative tests:** a DRC deck that has never been seen to *fail*
proves nothing when it passes. Every primitive below gets positive
tests (must pass DRC/LVS/PEX) and negative tests (one deliberate
mutation each; the deck/extractor **must** flag it, by rule class).
A negative test that passes silently = deck/extraction gap, recorded
as FAIL of the qualification, not waived. GF180 rule numbers are
[U] until the PDK layout manual is checked — this matrix names rule
*classes* and leaves the rule-ID column to be filled from the manual;
inventing rule IDs here would be a schema violation (physical-
constraint schema §2: [U] numeric = null + unknowns entry, abstain).

**Tool honesty:** Magic 8.3.715 qualified [M]; KLayout foundry-deck
DRC BLOCKED, install owner-gated (A3) ⇒ every "DRC pass" below is
Magic DRC ≠ foundry signoff, and must be labelled as such in results.

## 0. qualify_env gate (run first, before any primitive)

| # | Check | Pass evidence |
|---|---|---|
| E1 | Tool + PDK + deck versions pinned and hashed | version log + sha256 in result dir |
| E2 | Known-good reference cell (Int1 cap array, DRC0/LVS/PEX nominal CP003–CP005 [M]) re-runs clean | DRC0, LVS match, PEX ratio regresses vs 1.99911 nominal [M] |
| E3 | Known-bad reference (E2 cell + one spacing mutation) is flagged | DRC error naming the mutated layer pair |
| E4 | LVS device-recognition sanity: one MOS, one resistor, one cap, one PNP test cell each recognised with correct parameters | extraction report per device |
| E5 | PEX sanity: known strap geometry extracts R within stated tolerance of hand calc | Δ% recorded; tolerance frozen before run [P] |
| E6 | Grid/snap + unit convention (µm, database units) verified with a 1 µm ruler cell | extracted bbox = drawn bbox |

Gate rule: any E-row FAIL ⇒ stop; primitive results taken in a broken
environment are void, not "provisional".

## 1. ppolyf_u_1k resistor primitive — NOT qualified [M gap]

Existing: ppolyf_u (350 Ω/sq) 4×114 µm primitive DRC0/LVS/PEX PASS
[M]. The 1k type is the one that makes REG area-neutral vs resistor
baseline (pair 4–8 kµm² [E]) and is unqualified; min-width / voltage
coefficient / TC / matching rules [U]. Uses if REG not adopted:
Rnb140k + Rpb162k; bandgap R1 114/4, R2 1072/4 are ppolyf_u today.

| ID | Test | Type | Expected |
|---|---|---|---|
| R-P1 | Straight unit resistor, drawn W/L for a round square count | pos | DRC0; LVS R = squares × 1 kΩ/sq within PEX tolerance frozen at E5 |
| R-P2 | Folded/serpentine version, same squares, with dummy end segments | pos | DRC0/LVS match; PEX R vs R-P1 Δ reported (bend/end effects itemised, not assumed zero) |
| R-P3 | Contact array variants (min contacts vs full-width strap) | pos | DRC0; strap/contact R extracted explicitly |
| R-P4 | Resistor in well/substrate context as used (guard, spacing to n-well, metal over resistor) | pos | DRC0; parasitic C to substrate extracted |
| R-P5 | Matched pair, common-centroid/interdigitated, dummy ends | pos | DRC0/LVS; PEX ratio error reported |
| R-N1 | Width shrunk below drawn min (one grid step under PDK min once known) | neg | DRC width-class error |
| R-N2 | Spacing to adjacent poly/metal shrunk below min | neg | DRC spacing-class error |
| R-N3 | Contact omitted / contact off resistor body | neg | DRC contact-class error or LVS open — either flagged, silence = FAIL |
| R-N4 | Terminals swapped in schematic vs layout (asymmetric fold) | neg | LVS mismatch (if symmetric, test is void — redesign test, record why) |
| R-N5 | Dummy end segment shorted to a terminal | neg | LVS mismatch / extra device |
| R-N6 | Wrong layer flavour (ppolyf_u drawn, ppolyf_u_1k in schematic) | neg | LVS device-type mismatch — proves flavour recognition, the exact R1/R2-vs-Rnb confusion risk |

Acceptance: all pos DRC0/LVS/PEX with R error vs squares reported;
all neg flagged. TC/VC/matching numbers remain [U] until PDK manual /
characterisation — qualification here is geometric + extraction only,
and must not be quoted as resistor matching evidence.

## 2. Int2 unit capacitor + array — PCell regen required [M]

Existing: Int1 cap array CC DRC0/LVS/PEX nominal, ratio 1.99911 PEX
fringe, nominal only, NOT mismatch qual [M]. Int2 Cs=Cd=0.25 pF,
Cf=1 pF [M]; unit cap needs PCell regen, do not hand-scale [M].
Int2 area 0.018–0.036 mm² total is scaled-unit [E] until this closes.

| ID | Test | Type | Expected |
|---|---|---|---|
| C-P1 | PCell-generated Int2 unit cap at target unit value | pos | DRC0; PEX C vs PCell nominal Δ% reported; bottom-plate parasitic extracted separately |
| C-P2 | CC array for Cs:Cf = 1:4 with dummy ring, tie mesh as drawn for Int1 | pos | DRC0/LVS; PEX ratio vs 0.25 reported like Int1's 1.99911 precedent |
| C-P3 | Array abutted to Int1 array (shared-perimeter variant O2) | pos | DRC0/LVS; ratio Δ vs C-P2 reported — A/B evidence, sharing default remains false |
| C-P4 | Plate-tie routing variants (top/bottom plate to quiet net) | pos | DRC0; tie-mesh R extracted (feeds §5) |
| C-N1 | One unit cap rotated 90° inside CC array | neg | Flagged by symmetry/orientation check — if DRC/LVS silent (likely), the *checklist* must catch it: record as process control, not deck control |
| C-N2 | Dummy ring unit tied to a signal plate instead of quiet net | neg | LVS mismatch |
| C-N3 | Missing via in plate strap | neg | LVS open / PEX R anomaly flagged |
| C-N4 | Unit cap hand-scaled (non-PCell geometry) submitted as Int2 unit | neg | Rejected at review gate by provenance check (PCell parameter log absent) — process negative test |
| C-N5 | Plate spacing shrunk below min | neg | DRC spacing-class error |

Acceptance: ratio + fringe + bottom-plate numbers reported nominal;
mismatch remains unqualified until MC with extracted mismatch model —
do not upgrade Int1's nominal precedent into a matching claim.

## 3. PNP common-centroid array (bandgap Q1×1 : Q2×8) — not drawn [M]

Geometry [M]: PNP 10×10, Q1×1 vs Q2×8, ΔVeb = (kT/q)·ln 8. Bandgap
area ~0.075 mm² is a single [U] estimate; this primitive is on the
path to retiring it (O6). Servo offset MC also unrun [M] — layout
qual does not substitute for it.

| ID | Test | Type | Expected |
|---|---|---|---|
| Q-P1 | Single PNP unit cell with substrate/collector ties as in product context | pos | DRC0; LVS recognises PNP with correct area; terminal parasitics extracted |
| Q-P2 | 3×3 CC array: Q1 centre, Q2×8 around, dummy ring | pos | DRC0/LVS; centroid offset = 0 by construction, verified from extracted centroids, not eyeballed |
| Q-P3 | Base/emitter routing symmetric, equal strap lengths Q1 vs Q2 units | pos | PEX strap R per unit reported; asymmetry ΔR itemised |
| Q-P4 | Array with guard ring + spacing to servo OTA / resistors as floorplanned | pos | DRC0; well/substrate tie continuity LVS-clean |
| Q-N1 | Q1 moved off-centre by one unit pitch | neg | Centroid check flags offset (scripted check; DRC will not) |
| Q-N2 | One Q2 unit omitted (1:7) | neg | LVS device-count/area mismatch |
| Q-N3 | Collector/substrate tie omitted on one unit | neg | LVS mismatch or DRC tie-class error; silence = FAIL |
| Q-N4 | Dummy PNP terminals left floating | neg | LVS floating-node / antenna-class flag; if silent, checklist control recorded |
| Q-N5 | Emitter/base straps shorted by one via misplacement | neg | LVS short mismatch |

Acceptance: centroid + strap-R asymmetry + tie continuity evidenced;
ΔVeb accuracy still depends on mismatch MC (unrun) and thermal
gradient [U] — array qual ≠ bandgap TC qual (±29 ppm/K [M] is
schematic-level until extracted re-sim).

## 4. MOS matched-array template (10 µm finger) — template prep [P]

Devices [M decks]: input 130/1.8 m13, fold 110/7.9 m11 (critical CC
pairs, offset σ 0.565–0.614 mV class), cascode 40/4 m4, tail 80/2 m8,
mirror src 30/2 m3, mirror cascode 120/4 m12 (ratio 3:12
interdigitated), bias fold ref 22/7.9 drawn 2×11 µm — finger-width
inconsistency vs 10 µm unit [M]; unifying is a schematic change,
re-verify OP, owner-visible. REG replica devices must share finger
width/orientation/dummies with OTA devices or the REG mismatch
estimate is void [M].

| ID | Test | Type | Expected |
|---|---|---|---|
| M-P1 | CC pair template at m13/m11 scale, dummy fingers each end | pos | DRC0/LVS; extracted centroid offset 0; well-edge distance equal both members |
| M-P2 | Ratio array 3:12 interdigitated (mirror) | pos | DRC0/LVS; PEX gate/source strap R per unit reported |
| M-P3 | Replica abutment cell (REG nb/pb stacks beside OTA devices) | pos | Same finger width/orientation/environment verified by scripted audit vs constraint schema |
| M-P4 | Pair in n-well context, well tie to AVDD, spacing to comparator/bandgap wells | pos | DRC0; latch-up spacing vs PDK rule once extracted [U today] |
| M-P5 | High-Z node routing template (n1/n2): short, shielded, no phi crossing | pos | PEX ΔCp reported against budget derived from SC ≤500 µV (budget value itself still [U] — derive before layout, baseline Cp ≈733 fF [M]) |
| M-N1 | One pair member rotated 180°/mirrored | neg | Orientation audit flags; DRC/LVS silence expected and recorded as process control |
| M-N2 | Dummy finger omitted at one end only | neg | Environment audit flags asymmetry |
| M-N3 | Finger width 11 µm unit inside 10 µm array (the known fold-ref defect, reproduced deliberately) | neg | Finger-width consistency check flags — this negative test must exist because the defect already occurred once [M] |
| M-N4 | Well tie omitted / well split between pair members | neg | DRC/LVS tie-class flag; silence = FAIL |
| M-N5 | Phi routing crossed over n1 in template | neg | Forbidden-crossing check flags (constraint-schema routing rule) |
| M-N6 | Source strap via omitted on one finger | neg | LVS/PEX R anomaly flagged |

Acceptance: template + scripted audits (centroid, orientation, finger
width, environment, forbidden crossings) all evidenced; audits are
part of qualification because DRC/LVS cannot see matching intent.
Offset σ evidence remains schematic MC until extracted MC re-runs.

## 5. Dummy-tie mesh (cap dummy ring + MOS dummies) — R unextracted [U]

Existing: Int1 CC array 12-unit tied ring DRC0/LVS/PEX nominal [M];
dummy-ring tie mesh resistance unextracted [M/U]; sharing variants
O2/O5 would lean on this mesh. Antenna/EM on large tied mesh [U].

| ID | Test | Type | Expected |
|---|---|---|---|
| D-P1 | As-drawn Int1 dummy ring: extract tie-mesh R from each dummy unit to quiet-net tap | pos | R per unit + worst-case reported; budget derived from coupling/noise before layout [P], value [U] today |
| D-P2 | Multi-tap variant (taps per side) | pos | Worst R reduction quantified vs D-P1; area cost itemised |
| D-P3 | Shared-perimeter mesh (O2 variant) | pos | R + cross-channel coupling path reported; A/B vs D-P1 |
| D-P4 | MOS dummy-finger tie (gate/source/drain to quiet rail) in template §4 | pos | DRC0/LVS; no floating dummy terminal |
| D-N1 | Dummy ring tied at a single corner point only | neg | Extracted worst-R exceeds budget ⇒ flagged by PEX acceptance check (not DRC) |
| D-N2 | Dummy unit left floating | neg | LVS floating/antenna flag; silence = FAIL |
| D-N3 | Tie mesh shorted to signal plate | neg | LVS mismatch |
| D-N4 | Tie strap necked below EM width for assumed tie current | neg | EM check flags once current + rule known [U]; until then recorded as open check, not passed |

Acceptance: mesh R numbers exist and are compared to a pre-derived
budget; "tied" as a schematic statement is not evidence.

## 6. PEX acceptance template (every primitive, every block)

Report explicitly, identical-condition vs schematic baseline:
ΔCp(n1) · cap ratio + fringe · dummy-tie mesh R · nb/pb routing R/C ·
phi coupling · strap R asymmetries · extracted device parameters vs
schematic. Acceptance rows where applicable: SC ≤500 µV, PM ≥28°,
SNDR-est f0 ≥85 dB, offset/ratio MC, nb noise/PSRR, startup ramps.
FAILs retained; optimizer never certifies its own output; [U] rule ⇒
ABSTAIN, no signoff claim (physical-constraint schema §3).

## 7. Sequence + gates

qualify_env (E1–E6) → §1–§5 primitives (order: MOS template + dummy
tie first — they gate OTA/REG cell; PNP + Int2 cap next — they retire
the bandgap/Int2 [U] areas; ppolyf_u_1k only if resistor baseline
survives REG decision) → OTA cell → bias cell → caps → comparator/
bandgap/switches → AFE assembly extracted sim. Each step DRC/LVS/
PEX-gated. **None of this starts live without owner opening the
layout gate**; F5/REG adoption (A1), REG recentring re-verify,
KLayout install (A3) remain owner decisions. This matrix is the
checklist that makes that gate cheap to open, not a start.
