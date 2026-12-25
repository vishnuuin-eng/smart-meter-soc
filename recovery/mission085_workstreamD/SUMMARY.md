# Mission085 Workstream D — physical integration investigation

2026-12-25. Isolated analysis only. **Production HOLD, no push, trial RTL
not promoted.** Labels: **MEASURED** (parsed from run artefacts this
session, `analyse085.py` → `analysis085.json`), **HISTORICAL** (prior
checkpoint evidence), **ESTIMATE/SCENARIO**, **NOT_RUN**.

## Verdict in one line
The 12-macro (8 imem + 4 dmem) / 1.50 mm² AFE-keepout floorplan is
placement/GRT-feasible but **DRT convergence is unproven and the iter1
violation population is a diffuse Metal2 problem, not macro pin-access**;
SRAM PDN hookup is historically proven for the identical `pdn_cfg.tcl`
but **not re-proven by a DEF-level check on this 12-macro run**; analog
isolation is pad-segment only — no drawn guard ring, no analog PDN grid,
and digital M4/M5 (signal + PDN) still crosses the keepout.

## 1. DRT continuation feasibility — NOT_RUN, with measured reason
- Setup exists: step-40 DRT-input `.odb` (50 MB) preserved in
  `project/meter/recovery/mission069_floorplan_gates/trial/pnr/runs/RUN_2026-12-25_08-08-32/`,
  LibreLane present at `~/workspace/tools/pnr-venv/bin/librelane`.
- But resume **replays DRT from iteration 0** (Mission069 SUMMARY).
  Measured elapsed in `drt069_resume.log`: iter0 17m28s, iter1 16m47s,
  iter2 reached only 60% (3,183) inside the 45-min cap. Reaching any
  state beyond existing evidence therefore needs >34 min + iter2
  remainder under contention — **not feasible inside a <30 min bound**,
  and a <30 min rerun would only reproduce iter0/iter1. Not run.
- Trajectory (MEASURED, DRT-0199 finals; Mission070 correction applied):
  iter0 **10,588** (8,351 was pre-recheck) → iter1 **3,456** (−67%) →
  iter2 **3,183 @60% cap-killed** (−8% at the 60% point). Flattening
  tail; no convergence claim. Extrapolating a zero crossing from three
  points (one partial) would be fabrication — not done.

## 2. Congestion / violation anatomy (MEASURED, new this session)
Parsed `chip_pads.drc-1.rpt` (iter1, exactly 3,456 entries):
- **By type:** Short 2,311 (67%), Metal Spacing 1,128 (33%), NS Metal 9,
  SpacingRange 8.
- **By layer: Metal2 3,362 (97.3%)**, Metal3 71, Metal4 12, Metal5 10,
  Metal1 1. Yet GRT reported congestion only **3** (M2 33.8% usage,
  M3 37.0%, M4 10.9%, M5 11.0%) — so this is **not** GRT overflow; it is
  detailed-route M2 pin-access/track contention at 46.0% GPL density
  with `GRT_LAYER_ADJUSTMENTS [0,0.5,0.5,0,0]` already derating M2/M3.
  M4/M5 have ~89% spare GRT capacity and almost no DRT violations:
  demand is not being pushed up-stack enough.
- **Diffuse, not localised:** 2,425 distinct nets; top net VDD (86),
  VSS (60), then ≤37. Only 432/3,456 violations have an `inst:` source.
  No single net/block fix exists.
- **Not macro pin-access:** only **58/3,456 (1.7%) within 20 µm of a
  macro footprint**, 5 inside a footprint, 70 in the 40 µm AFE–macro
  gap. The 298.7 µm vertical channels carry 1,605 (46%) simply because
  that is where the logic is.
- **Per logic-bearing area (approx.):** north strip worst
  ~1,559 viol/mm² (524 in 160 µm strip), vertical channels ~1,172,
  horizontal channels ~1,100, east strip ~919, AFE gap ~689. North
  strip (LCD pad fanout side) is the densest region — first place to
  look, but it holds only 15% of violations.
- 201/3,456 (5.8%) within 30 µm of a core edge — the 5aq edge-tile
  failure mode is not dominant here.
- VDD/VSS appear in 146 violations, mostly M2 against the east/north
  ring/strap geometry (x≈2908–2918) — PDN M2 fingers compete with
  signal M2 at the ring; a contributor, not the cause.

## 3. SRAM PDN (HISTORICAL proof + MEASURED consistency, gap stated)
- HISTORICAL (PNR_RESULTS 5ay/5az): with this exact PDN scheme every
  SRAM macro had 122–146 VDD + 144 VSS M3→M4 edge-tab vias and the
  core-to-pad tie was proven (`check_sram_pdn.py` PASS, ring
  15,056.8 µm, grid extent 368–2932 µm) on the 20-macro floorplan.
- MEASURED consistency on the 12-macro run: trial `pdn_cfg.tcl` is
  **byte-identical** to production `pnr/pdn_cfg.tcl`
  (sha256 `ffa23598…dad` both); `PDN_MACRO_CONNECTIONS` regex unchanged;
  macro columns/pitch-x unchanged, so edge-tab strap alignment
  (offset 0.6, pitch 298.4) carries over geometrically.
- **Gap:** this run's step-21 directory has no DEF (pruned), so
  `check_sram_pdn.py` could not be re-run for the 12-macro case.
  PSM still reports 652,846 power-grid violations (deferred checker
  error, macro-abstract class). Parsed step-21 PSM reports (MEASURED):
  VDD 3,540 / VSS 4,632 unconnected shapes listed, of which 3,154 /
  4,236 centres fall inside the 12 macro footprints (abstract-internal
  geometry PSM cannot see through, per 5ay root cause); remainder is
  tap/IO/logic pre-placement classes. **This neither proves nor
  refutes 12-macro hookup** — label: *expected-good by construction,
  unverified on this run*. PDN-0110 no-via warnings: 31 (vs 40 on
  20 macros; tab-end class).

## 4. Analog/digital isolation (MEASURED from config, gaps are the finding)
Present:
- South analog pad segment isolated by `brk_s0/brk_s1` break cells;
  `u_pad_avdd/avss` explicitly excluded from core grid straps
  (`pdn_cfg.tcl` comment) — analog VDD segment feeds the keepout later.
- AFE keepout [380,380]–[2920,971] is a hard placement obstruction and
  M2/M3 routing obstruction (config_trial.yaml).
Absent / owed:
- **No analog PDN grid exists yet** — single CORE voltage domain;
  AVDD/AVSS distribution inside the keepout is undrawn. AFE power
  integrity is NOT_RUN.
- **M4/M5 digital signal and PDN straps cross over the full 2,540 µm
  keepout width** (only M2/M3 obstructed). East–west digital crossing
  and core-ring/strap coupling into the AFE are unreviewed; no
  shielding plane, no keepout-internal routing rules defined.
- **No guard ring / substrate isolation drawn or reserved** in the
  floorplan; keepout touches west/east/south core edges (0 µm lateral
  margin), so any guard/channel must come out of the 1.50 mm² itself.
- Digital clock/ADC-interface pads are east/south-east; no
  analog/digital crossing rules for phi1/phi2/comp clocks into the
  keepout are defined in the trial config.

## 5. Keepout margins (MEASURED geometry, SCENARIO guard reserve)
- Keepout 2,540×591 = **1,501,140 µm²**. Vs baseline parallel AFE
  estimate 1,270,000 µm²: **+231,140 µm² (+18.2%)** before guard rings,
  channels, decap, PDN. Cap-share (406,926) and CCIA (513,426) fit
  with >0.98 mm² spare — for those, 1.50 mm² is oversized.
- AFE→macro row0 gap **40 µm**; vertical macro channels 298.7 µm;
  horizontal channels 100.8 µm; east strip 438.7 µm; north strip 160 µm.
- SCENARIO (reserve guard/channel on N/E/W inside keepout):
  10 µm → eff. 1,464,120 (+194,120 vs baseline); 20 µm → 1,427,500
  (+157,500); 30 µm → 1,391,280 (+121,280); 40 µm → 1,355,460
  (+85,460). Baseline still fits in all scenarios, but margin is
  consumed fast and drawn AFE area is still an estimate, not layout.

## 6. Next experiment plan (ranked, each with falsifier)
1. **M2-relief GRT A/B from the preserved step-40 `.odb`** (no full
   LibreLane replay): variant `GRT_LAYER_ADJUSTMENTS [0,0.7,0.3,0,0]`
   and/or M2 max-layer promotion for long nets; measure GRT demand
   shift, then DRT iter0 only (~18 min measured). Falsifier: iter0
   violations not <10,588 by ≥20% → M2 derating is not the lever;
   density/placement is. This is the cheapest decisive test.
2. **North-strip relief:** widen north strip 160→220 µm by shifting
   dmem row south into horizontal channel (100.8→~41 µm) or accept
   1.35 mm² keepout (GPL est. 43.6% vs 46.0%) — geometry check first,
   then GRT+DRT iter0/1. Falsifier: north viol/mm² unchanged.
3. **Long DRT window** only after 1–2: uncontended multi-hour run,
   `DRT_OPT_ITERS` 12, save DRC report every iter, checkpoint `.odb`
   per iter so resume never replays from 0. Success = 0 violations;
   plateau >0 after iter4 (cf. old floorplan 259@iter4) = floorplan
   change required, not more iterations.
4. **12-macro PDN re-proof:** rerun front-end to GeneratePDN
   (~7–12 min HISTORICAL), keep the DEF, run `check_sram_pdn.py`;
   gate = ≥1 (expect >100) VDD+VSS edge-tab vias on all 12 macros +
   ring length ≥4,000 µm. Also EM/IR on macro straps — NOT_RUN to date.
5. **Isolation definition before AFE layout:** decide M4/M5-over-AFE
   policy (obstruct M4 too? shield layer? strap keep-off), guard-ring
   width/type and which side of the 40 µm gap it lives on, AVDD grid
   topology from the isolated south segment, clock crossing rules.
   Recompute effective keepout with the chosen reserve (Section 5).
6. Post-route STA/DRC/LVS remain gated on DRT = 0; mid-PnR STA tt
   WNS/TNS = 0 (HISTORICAL, Mission068/069) is not signoff.

## Evidence / hashes
`analysis085.json` (full counters + hashes), `analyse085.py`
(reproducible parse), `evidence_extract/` (068/069 summaries, configs).
Key sha256: drc-1.rpt `c7d5cc10…d2f`, config_trial.yaml
`93e45756…289`, pdn_cfg.tcl `ffa23598…dad`, drt069_resume.log
`15a8ca30…706`, 068 ZIP `78bcb18a…f74`, 069 ZIP `8b14774c…d17`.
Trial RTL/config untouched; nothing pushed; production HOLD.
