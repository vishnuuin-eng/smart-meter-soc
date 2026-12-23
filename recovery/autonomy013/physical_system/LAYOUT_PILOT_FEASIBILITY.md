# AUTONOMY-013 Task D — Layout pilot feasibility

**Verdict: cell-level layout is proven for mirror/bias/servo/trim families;
AFE-assembly layout is NOT feasible to claim today** — OTA, bandgap assembly,
comparator and switch/driver cells are undrawn, foundry DRC is BLOCKED, and
the area ledger FAILs at every approved frame (AFE_AREA_LEDGER.md).
A bounded pilot is feasible *after* the owner keepout decision; its scope
and acceptance are defined below. No layout/routing run, no KLayout install
in this task. Labels [M]/[E]/[P]/[U] as before.

## 1. DRC/LVS/PEX status per block

| Block | Area | Magic DRC | netgen LVS | PEX | Foundry (KLayout) | Source |
|---|---:|---|---|---|---|---|
| W60/L2 ABBA mirror | 1,360 µm² | 0 hier+flat | PASS unique | cap-only | BLOCKED (deck crash) | mission003/layout |
| WS cascode 1:4 single-row | 4,449 µm² | 0 | PASS unique | cap 318.5 fF; R-PEX err −0.008% | BEOL subset **995 items** (M1.2a×765, M2.2a×230) — real spacing violations Magic missed | mission004/005 |
| WS cascode two-row | 3,560 µm² | 0 | PASS unique | cap 271 fF; R-PEX err +0.297%, Rout 1,066 kΩ | BEOL+via subsets 0 items; full deck BLOCKED | mission005/physical |
| Gensplit cascode / pmirror_ratio / rset_snake | 3,527/1,604/991 µm² | 0 all | PASS unique all | cap+R all | BLOCKED | mission007/physical |
| servo_amp / comp_rc / trim_rset / clamp_valid | 1,501/2,184/9,050/1,681 µm² | 0 all | PASS unique all | cap+R all | BLOCKED | mission008/physical |
| Int1 cap array (CC) | 24,024 µm²/ch | geometry-only (CP004); CP003 non-CC connected array DRC0/LVS PASS ratio 1.99911 | — | fringe only, no mismatch qual | BLOCKED | 008/009 audit |
| Chopper switch array | 1,268.8 µm²/ch | 0 | PASS unique | cap-only, Ron 1.40 kΩ @ stated bias | BLOCKED | mission012/physical_fw |
| OTA (F5/chopper candidate) | gate 3,766 µm² ea; rect 100×122.4 µm in Option C [E] | NOT_RUN — no cell | NOT_RUN | NOT_RUN | BLOCKED | 009/011 |
| Bandgap assembly | 75k [U] row | NOT_RUN (ref cells above subsumed) | NOT_RUN | NOT_RUN | BLOCKED | 009 |
| Comparator ×3 | 15k [U] row | NOT_RUN — no cell, gate area unknown | NOT_RUN | NOT_RUN | BLOCKED | 009 |
| Switches/drivers/level-shift remainder | 16.194k of 20k row [U] | NOT_RUN; 1.6 V rail undesigned | NOT_RUN | NOT_RUN | BLOCKED | 012/016 |
| PGA (incl. WL×2 input) | 16k/ch [E] | NOT_RUN | NOT_RUN | NOT_RUN | BLOCKED | 010/016 |
| 3-channel AFE assembly | — | NOT_RUN | NOT_RUN | NOT_RUN | BLOCKED | — |
| Digital top (DRT) | die 3.3×3.3 mm | 259 violations iter4 preserved (231@iter5 UNVERIFIED, retired — do not cite); freeze CP005-FREEZE-CANDIDATE-1 unsigned, A0 not launched | NOT_RUN post-route | NOT_RUN | BLOCKED | 008/009 |

KLayout foundry DRC: BLOCKED_KLAYOUT_DECK_TOOL_MISMATCH (0.28.16 vs deck
requiring ≥0.30.x class; deep-mode "Heap lost", antenna/cup/FEOL crashes
reproduced mission003–008). Magic DRC 0 ≠ foundry signoff on every row.
EM/IR, latch-up, antenna, density/fill: NOT_RUN/unproven. Mutation testing
is a strength of the existing flow (6/6 mission003, 5/5 mission004 detected
by LVS) and must be retained for every new cell.

## 2. Matching / guard / routing-channel feasibility (pilot design rules)

- **Matching:** proven patterns exist — ABBA/common-centroid unit arrays
  with end dummies and asserted centroids (mirror, cascode rotational pair
  symmetry, gensplit GEN at four corners, servo diff pair CC, chop array
  XABCDDCBAX). Pilot must reuse unit-finger discipline for OTA input pair +
  cascode mirrors (mpc m24 is now the largest delta), keep Int1 dummy rings
  drawn [M], identical V/I/N channel modules (011 Option C: 344 µm module,
  454 µm for I+PGA, 15 µm inter-channel corridors [P]). PGA on I only breaks
  V/I/N symmetry — gradient asymmetry [U]. Cap-dummy sharing (O2) is the
  largest area pool and highest matching risk: pilot A/B only, ratio +
  mismatch MC vs unshared, identical conditions; never book before evidence.
- **Guard/substrate:** cells use VSS-tied guard/body rings; shared-ring
  savings (O5) are void if PDK latch-up/well rules force per-block rings —
  rules are [U] until layout-manual extraction (offline, no gate). Shared
  guard = shared substrate return: comparator/digital noise and channel
  crosstalk must be measured extracted, not assumed. Bandgap guard ring
  inside its rect [P]; decap locality is functional (Cnb in REG noise
  result), so decap sharing (O3) overlaps O5 — count once.
- **Routing channels:** Option C pilot corridors [P, from allowance, not
  routed]: north bias/reference distribution 1280×12 µm at y253 (M4/M5
  over-block, coupling [U]) + 3 vertical guard/substrate corridors
  10×255 µm + east reserve 93×255 µm; ~32k unassigned local routing.
  M2/M3 are obstructed over the keepout (digital side), M4/M5 left for
  PDN/top crossing — analog internal routing must live on M1–M3 inside the
  strip with M4/M5 trunks over cap arrays only with shielding evidence.
  Star nb/pb + shielded phi channels [P]; phi/chop aggressors vs nb/Cnb
  and cap-array top plate are the coupling risks. Height binds: Int1
  156 µm tall wastes height at C/C+ unless genuine 2-D packing (second row
  above/beside Int1) is drawn — the 011 abstract-rect pack (0 overlaps)
  proves geometry possibility, not routability.

## 3. ALIGN / Glayout applicability [U — no repo evidence]

No ALIGN or Glayout use, PDK abstraction, or evaluation exists in the
audited recovery tree (grep: no hits). Applicability is therefore
**unproven for gf180mcuD in this project**, regardless of upstream claims:
both tool classes need a PDK technology abstraction (layer/rule/PCell
mapping) whose fidelity to the gf180mcuD Magic/KLayout decks would itself
need qualification, and neither addresses the actual blockers (undrawn
bandgap/comparator/drivers, foundry-deck mismatch, area FAIL, MC sigma).
Plausible scope *if* evaluated: primitive-cell generation (mirror/OTA
finger arrays) where hand-templated Magic generators already work and are
mutation-tested — so the burden of proof is equivalence-or-better on
DRC/LVS/PEX + extracted performance vs the existing cells, plus install/
licence review (owner gate if privileged/paid). Recommendation: **do not
adopt as a closure path**; optional offline spike only after keepout
decision, acceptance = same cell (two-row cascode) regenerated, Magic
DRC0 + LVS PASS unique + R-PEX err within ±0.1 pp of +0.297% + foundry
BEOL subset 0 items, else reject. Cap arrays, trim resistor snake,
bandgap PNP/resistor assembly are poor fits for generic generators [E].

## 4. Bounded pilot (prepared, NOT launched; needs owner keepout choice)

Order by uncertainty retired per effort (O6): (1) bandgap assembly cell
(75k [U] — largest single unknown; PNP/resistor folding, guard/decap
sharing with bias), (2) comparator cell (15k [U]), (3) OTA cell folded to
chosen strip height with CC pair + m24 cascode mirrors + clamp (retires
multiplier [E] and clamp footprint), (4) switch/driver/1.6 V rail cell
(16.194k remainder), (5) one full channel slice abutment + extracted
SC/PM/SNDR-est/offset-MC vs schematic, identical conditions.
Acceptance per cell: Magic DRC0 hier+flat, LVS PASS unique, cap+R PEX,
mutation matrix detected, post-layout sim vs pre-layout at same corners,
area vs ledger row reported either direction (growth is a valid result).
Assembly acceptance: drawn pack ≤ usable at chosen frame with routed
(not allowance) channels; FAILs retained. Foundry DRC remains BLOCKED
until owner KLayout decision — pilot results must be labelled
"Magic-verified, foundry NOT_RUN" throughout.
