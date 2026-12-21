# Physical plan — F5 + regulated bias, offline prep (analysis only)

**Status: OFFLINE PREPARATION ONLY. No layout drawn, no routing
launched, no freeze signed, no install performed, nothing pushed.
Owner adoption gate (F5 vs candB) ≠ layout start; layout start ≠
signoff. Every area below is an estimate with stated multiplier —
fit inside the keepout is NOT claimed.**

Labels: **[M]** measured / verified in files · **[E]** estimate ·
**[P]** provisional · **[U]** unknown.

## 1. Fixed frame [M]

| Item | Value |
|---|---|
| Die / core | 3.3×3.3 mm / [380,380]–[2920,2920] µm |
| South AFE keepout | [380,380]–[2030,580] µm = 1650×200 µm = **0.33 mm²**, hard FP obstruction + Metal2/3 routing obstructions |
| Logic / SRAM area | 1.037 mm² / 3.109 mm² (20 SRAM macros, fixed locations; SRAM row at keepout top edge y=580) |
| AFE power tt | 4.77 mW (3 ch; F5 OTA 0.5123 mW/OTA) |
| F5 OTA+bias gate area | 4,474 µm² (OTA 3,766 + bias 708; **resistors excluded**) |
| Cap array status | Int1 common-centroid array exists: 2 pF MIM unit, Cs/Cd diagonal + Cf, 12-unit dummy ring (tied in v3), Magic DRC 0 / LVS match / PEX nominal [M CP003–CP005] |
| Tools | Magic 8.3.715 workspace-qualified [M]; KLayout 0.28.16 deck BLOCKED, 0.30.9 reviewed, privileged install NOT approved [M] |
| Freeze/A0 | §6 — candidate verified, form UNSIGNED, A0 planned not launched |

Keepout shape constraint [E]: 200 µm strip height is the binding
dimension, not total area. Any block taller than ~180 µm (after guard
rings / supply rails) must be split or rotated; the existing Int1 cap
array at 0.024 mm²/ch [M] is ~155×155 µm if square [E] — fits height
with little margin. Floorplan must be strip-aware from the start:
3 channels side by side along 1650 µm ⇒ ~550 µm/channel width [E],
bandgap + bias_gen + decap sharing the remaining length or a channel
slot [P].

## 2. Device-level layout inventory (F5 OTA + bias)

Geometry from F5 decks [M]; gate area = W×L summed [E arithmetic,
matches 4,474 µm² headline].

| Device | W/L (µm) | Fingers m | Gate µm² | Matching class |
|---|---|---|---|---|
| Input pair mp1/mp2 | 130/1.8 | 13×10 µm | 234 ea | **Critical pair** — offset σ 0.565 mV [M]; common-centroid |
| Fold pair mnf1/mnf2 | 110/7.9 | 11×10 µm | 869 ea | **Critical pair** — flicker + offset dominant [M]; common-centroid |
| Cascode pair mnc1/mnc2 | 40/4 | 4×10 µm | 160 ea | Matched pair, symmetric about OTA axis |
| Tail mtail | 80/2 | 8×10 µm | 160 | Single, dummy fingers |
| Mirror src mpref/mpout | 30/2 | 3×10 µm | 60 ea | Ratio pair with cascode mirror |
| Mirror cascode mpc1/mpc2 | 120/4 | 12×10 µm | 480 ea | **Ratio-critical** m3:m12 class; interdigitate |
| Bias: mbpr/mbpref | 10/2 | 1 | 20 ea | Reference, match tail/mirror unit |
| Bias: mbnr/mbnref (fold ref) | 22/7.9 | 2×11 µm* | 174 ea | Match fold unit (J replica) |
| Bias: mbncs/mbpcs | 40/4 | 4×10 µm | 160 ea | Match cascode pair |
| **OTA total** | | | **3,766** | |
| **bias_gen total (shared ×1)** | | | **708** | |
| Rnb 140 kΩ / Rpb 162 kΩ | §3 | | excluded [M] | Absolute tol/TC critical |

\* Deck uses w=11u m=2 for fold reference vs w=10u fingers in OTA
[M deck] — finger-width inconsistency to resolve at layout (same
unit finger preferred for matching [P]); schematic change if unified
⇒ re-verify OP, owner-visible.

Matching/layout rules proposed [P, standard analog practice, GF180
rule specifics U until PDK layout manual checked]:
- Input + fold pairs: common-centroid with dummy fingers both ends,
  same orientation, identical local environment (well edge distance,
  metal coverage); centroid axis aligned with expected thermal
  gradient from SRAM/digital (north) [E].
- Mirror ratio devices: unit-finger interdigitation (3:12), dummies.
- All matched devices: same finger width 10 µm as drawn [M], no
  rotation between pair members; stress keepout from keepout edge /
  SRAM macros — distance TBD from PDK rules [U].
- Guard rings: NMOS arrays in p-substrate — substrate guard ring +
  separate analog ground return [P]; PMOS n-well ties to analog VDD,
  well separation between OTA / comparator / bandgap [P]. Triple-well
  availability in gf180mcuD for isolated NMOS: **[U]** — check before
  floorplan; do not assume.
- High-impedance nodes n1/n2 (summing, Cp≈733 fF already [M]),
  nd1/nd2, na: shortest possible routing, shielded by quiet analog
  ground, no phi-clock crossings; parasitic budget: added Cp on n1
  directly degrades SC charge transfer (Day-1: Cs/Cf ×0.5 ⇒ error
  2,836 µV [M] — n1 parasitics are first-order, PEX acceptance §5).
- nb_cascn / pb_* bias routing: shielded star from bias_gen,
  local decap per OTA (MOS or MIM, est. 1–5 pF/OTA [E]) — mandatory
  if servo-regulated bias (R3) is chosen, recommended regardless.
- Output routing to comparator: keep away from input/summing nodes;
  phi1/phi2 clock routing orthogonal + shielded, matched load.
- Cap arrays: retain CP004 common-centroid unit approach [M];
  top-plate orientation consistent (parasitic to quiet node [P]);
  dummy ring tied (v3 [M]), dummy-tie mesh resistance checked in PEX.

## 3. Resistor layout estimates [E]

PDK sheet values [M PDK params]: ppolyf_u rsh=350 Ω/sq,
ppolyf_u_1k rsh=1000 Ω/sq (corner variants exist, e.g. 420/1200 —
tolerance extraction is Phase-0 work in REGULATED_BIAS_PROPOSAL.md).

| Resistor | Squares @350 | Squares @1k | Layout est. @350 | Layout est. @1k |
|---|---|---|---|---|
| Rnb 140 kΩ | 400 | 140 | 12–25 kµm² | 2–4 kµm² |
| Rpb 162 kΩ | 463 | 162 | 14–28 kµm² | 2.5–4.5 kµm² |
| Pair | | | **25–50 kµm²** | **4–8 kµm²** |

Estimates assume W=2–4 µm serpentine with spacing/dummies [E];
minimum width, voltage coefficient, TC, and matching rules [U].
Serpentine orientation uniform, dummy end segments, Kelvin taps not
needed (2-terminal bias) [P]. **If replica/regulated bias (R1/R3) is
adopted, Rnb (and possibly Rpb) layout area is deleted** — the single
largest area uncertainty in the bias block disappears with it.
Bandgap resistors (existing design, R1 ppolyf_u 114/4 µm class [M
primitive]) are inside the bandgap estimate §4.

## 4. Block area roll-up vs keepout [E]

Layout multiplier for analog blocks: 2.5–4× gate area (matching
dummies, guard rings, routing, well spacing) [E assumption, stated].

| Block | Basis | Est. layout mm² |
|---|---|---|
| 6× OTA (3 ch × Int1/Int2, F5 sizing assumed all) | 3,766 µm² gate ×2.5–4 ×6 | 0.056–0.090 |
| bias_gen + replica/regulated increment | 708 gate + R1/R3 additions (§3, bias doc) | 0.002–0.020 |
| Int1 cap arrays ×3 | 0.024/ch [M CP004] | 0.072 |
| Int2 cap arrays ×3 (0.25/0.25/1 pF) | scaled unit est. | 0.018–0.036 |
| Bandgap + reference | CP004 estimate [E] | ~0.075 |
| Comparators ×3 | no layout; gate est. [U] | 0.010–0.020 |
| Sampling switches + level shifters (D-27) | not designed [M] | 0.010–0.030 |
| Decap (supply + bias local) | CP004 ~0.018 [E] + bias decap | 0.018–0.030 |
| Routing channels, guard, separation (20–30 %) | on subtotal | 0.052–0.097 |
| **Total** | | **0.31–0.42** |
| Keepout | [M] | **0.33** |

**Reading [E]:** mid-estimate ≈0.36 mm² exceeds the keepout; low end
fits with ~6 % margin. Fit is **plausible but unproven** — exactly
the CP004 conclusion, unchanged by F5 (F5 saves 1,766 µm² gate/OTA vs
candB [M], ≈0.026–0.042 mm² layout over 6 OTAs [E], which helps but
does not close the uncertainty). Largest uncertainties: bandgap
0.075 (single estimate, no layout [U]), Int2 caps, D-27 switches,
routing/separation factor. Levers if over: replica bias (delete
resistors), cap-array dummy-ring optimisation (dummy ring costs
3.4× vs non-CC array [M CP004] — matching vs area trade, owner
visible), decap sharing, keepout renegotiation (digital floorplan
change ⇒ freeze/A0 impact, owner gate).

## 5. Layout execution sequence (when owner opens the gate)

Gate ≠ layout: owner adoption of F5 (+ bias option) authorises
*design freeze of the schematic*, not layout signoff. Proposed order,
each step DRC/LVS/PEX-gated before the next [P]:

1. **Primitive re-qualification** in current env (Magic 8.3.715 [M];
   KLayout DRC still BLOCKED — foundry-deck DRC cannot be claimed
   until install approved, owner gate A3).
2. **OTA cell** (one, reused ×6): matching arrays per §2, DRC/LVS,
   PEX; extracted re-simulation vs F5 acceptance matrix (SC err,
   PM, SNDR est., offset MC with layout parasitics). Acceptance:
   same rows as bias proposal §7; n1 parasitic increment reported
   explicitly vs 733 fF baseline [M].
3. **bias_gen cell** incl. chosen R1/R3 option + decap; nb routing
   star + per-OTA decap; extracted nb noise/PSRR check.
4. **Cap arrays** Int1 (exists [M], re-verify in env) + Int2 unit
   design; ratio PEX (CP003 ratio 1.99911 precedent [M]).
5. **Comparator, bandgap, switches (D-27)** — switches are on the
   critical path for any AFE-level extracted sim; currently
   NOT_STARTED [M].
6. **AFE assembly** in keepout strip: floorplan per §1, supply/ground
   star, substrate isolation, clock shielding; full AFE DRC/LVS/PEX;
   extracted 3-channel sim; EM/IR on analog supply rails.
7. **Chip-level**: analog block as macro into digital PnR (keepout
   already reserved [M]); pin/ESD interface check; density/fill;
   final DRC/LVS/antenna — all blocked today by D-02/D-05/D-11 class
   items [M registers].

No step above is authorised by this document. Effort/CPA: headline
CPA unknown; each step to be budgeted separately at gate opening [P].

## 6. RTL freeze / A0 prep status (no sign, no launch)

- Freeze candidate CP005-FREEZE-CANDIDATE-1: 33/33 hashes verified
  CP006 [M], aggregate `7ed375ae…b166f` [M], 27 RTL files manifested,
  firmware 14,718 B / 1,666 B reserve [M]. **Form UNSIGNED** —
  owner confirmation BLOCKED awaiting owner [M].
- A0 routing experiment: plan complete [M] — frozen config byte-copy,
  single diff DRT_OPT_ITERS 12→2, **240 min hard cap**, stage caps,
  early-stop rules (GRT congestion ≠0, iter1 ≥ iter0, cap, crash),
  evidence.json capture; preflight dry-run PASS [M]. **Not launched.**
  A1–A4 conditional, separate authorisation each.
- Routing state: DRT not converged; preserved 259 violations @iter4
  on stale netlist; 231 @iter5 UNVERIFIED, do not cite [M].
- Interactions with Day-2 prep items:
  - Regulated/replica bias: analog-only, **does not invalidate**
    freeze candidate; changes AFE area/power inside keepout only.
  - Chopping/AZ (if ever approved): RTL timing change ⇒
    **invalidates** candidate; freeze decision must sequence it.
  - Sampling-switch interface (D-27): if phi/comp clock interfaces
    change, RTL changes — confirm interface freeze or defer [M CP006].
  - Security root-of-trust scope (ROM/eFuse): owner disposition
    required before confirming freeze, or explicitly scope
    integrity-only first silicon [M CP006].
- KLayout privileged install (A3) remains pending; A0 acceptance
  cannot include KLayout foundry DRC until then [M].

## 7. PPA summary and owner gates

- PPA [M/E]: die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm²,
  keepout 0.33 mm², AFE 4.77 mW tt, F5 OTA 0.5123 mW / 4,474 µm²
  gate (resistors excluded — §3 corrects the picture), SNDR f0
  88.11 dB est. / f1 78.94 FAIL / 20 mV 67.90 FAIL retained.
  AFE layout roll-up est. 0.31–0.42 mm² vs 0.33 keepout — **fit
  unproven [E]**.
- CPA: headline unknown (no telemetry); this plan is analysis only.

**Owner decisions (consolidated, none taken here):**
1. Adopt F5 (+ bias option R1/R3) vs keep candB fallback (A1).
2. Flicker-corner policy / foundry query / chop-AZ study (A4/A5).
3. Sign/defer/reject RTL freeze form → A0 only, 240 min cap (A2).
4. KLayout 0.30.9 privileged install (A3).
5. Open analog layout gate (§5 sequence) — only after 1, and with
   D-27 switch design scoped.
6. Standards procurement, Python 3.13 rerun, G0, RD-012 HOLD —
   unchanged.
