# SM-RECOVERY-008 — AFE area / routing / physical audit (OFFLINE ONLY)

**Scope honoured:** file audit only. No ngspice/EDA/routing/layout run, no git push.
Mission008 (parallel) not touched; reconcile heads after it completes.
Labels: [M] measured/file-verified · [E] estimate · [P] proposal · [U] unknown.
**Verdict: AFE fit FAIL/unproven at nominal; DRT convergence FAIL/unproven;
foundry DRC BLOCKED. No fit, convergence, adoption, freeze or signoff claim.**

Reserved gates unchanged: RTL freeze signing / A0 launch, F5/REG adoption,
spec/amplitude change, KLayout install, foundry send, tapeout.

## 1. AFE area — frame and reconciliation

- Keepout [M]: south strip `[380,380]–[2030,580] µm` = 1650×200 µm =
  **0.330 mm²** (`pnr/config.yaml`: `FP_OBSTRUCTIONS` + Metal2/Metal3 routing
  obstructions over the same rectangle; Metal4/5 left for PDN/top crossing).
  Die 3300×3300 µm, core `[380,380]–[2920,2920]`.
- Usable strip [E]: ~180 µm height after guard/rails ⇒ 0.297 mm² usable,
  coincidentally equal to the prudent ≤0.297 mm² target (keepout −10%
  ECO/routing reserve [P]).
- Ledger (`mission/continuous-layout-ip/area_ledger.py` + `results.json`,
  ranges from C5/P4): **low 0.3132 / nominal (sum of midpoints) 0.3962 /
  high 0.4849 mm²**. Nominal gap **+66.25 kµm² (+20.1% of keepout)**;
  gap vs reserve target +99.25 kµm². Low headroom only 16.8 kµm² and still
  misses the reserve target by 16.2 kµm².
- **Reconciliation defect (must fix before subtracting any saving):** the
  older stated roll-up is 0.31–0.42, mid ≈0.36 mm² [E]. Sum-of-midpoints is
  0.396, i.e. +36.3 kµm² above stated mid; high 0.485 is the
  simultaneously-maximal sum the sources explicitly say not to quote as the
  roll-up. Sensitivity [E arithmetic]: if 50% of the routing/guard line is
  already inside the 2.5–4× OTA layout multiplier, nominal = 0.357 ≈ stated
  mid; if 100%, 0.317. Fitting nominal by accounting overlap alone would
  require ~84% overlap — not credible without a restated baseline. The bias
  line also does not state whether Rnb/Rpb layout is inside it, and the
  resistor-type baseline (350 Ω/sq vs 1 kΩ/sq) is unrecorded. Until restated
  in writing, every saving below is stated against its own explicit baseline
  and must not be double-subtracted.
- Height binds independently of area: nominal subtotal alone (317 kµm²,
  before routing/guard) already exceeds usable strip area (297 kµm²).
  Minimum-width shelf sketch (180 µm usable height, Int1 at drawn footprint,
  routing/guard unplaced): nominal width 1823 µm vs 1650 µm strip =
  **173 µm east overflow**; low scenario 1512 µm fits width only if every
  [U]/undesigned block lands at its low end simultaneously. A block taller
  than the ~180 µm usable height saves nothing usable however small its area.

## 2. Block breakdown (kµm²; per-channel ×3 where stated)

| Block | Low | Nominal | High | Label / source basis |
|---|---:|---:|---:|---|
| Bandgap + reference (shared) | 75 | **75.0** | 75 | [U] single estimate, no layout; servo/trim layout not done (mission007) |
| Bias gen + replica/regulated incr. (shared) | 2 | 11.0 | 20 | [E]; resistor inclusion ambiguous |
| Decap, supply + bias local (shared) | 18 | 24.0 | 30 | [E]; Cnb 2 pF is part of REG noise result, not deletable |
| Int1 cap array ×3 | 72 | **72.0** | 72 | [M] drawn CC array 154×156 µm = 24.0/ch; dummy ring = 3.4× non-CC |
| Int2 cap array ×3 | 18 | 27.0 | 36 | [E] scaled unit; PCell regen required, no hand-scale |
| OTA ×6 (Int1+Int2 × 3 ch) | 56 | **73.0** | 90 | [E] F5 gate 3,766 µm² ea [M] ×2.5–4 layout multiplier [E] |
| Comparator ×3 | 10 | 15.0 | 20 | [U] gate area unknown |
| Switches + level shifters (D-27) ×3 | 10 | 20.0 | 30 | [E] undesigned; 1.8/3.3 V crossing NOT_STARTED (CP004) |
| Subtotal | 261.0 | 317.0 | 373.0 | |
| Routing / guard / separation | 52.2 (20%) | **79.25 (25%)** | 111.9 (30%) | [E] of subtotal; overlap with OTA multiplier unresolved (§1) |
| **Total mm²** | **0.3132** | **0.3962** | **0.4849** | vs keepout 0.330 |

Largest nominal contributors (share of 396.25 kµm²): routing/guard 79.25
(20.0%), bandgap 75 (18.9%, [U]), OTA×6 73 (18.4%), Int1 caps 72 (18.2%,
[M]) — these four are 75% of the total. Next: Int2 27, decap 24, switches
20, comparator 15, bias 11. **Uncertainty is concentrated where evidence is
weakest:** bandgap [U] alone (75) exceeds the whole nominal keepout gap
(66.25); comparator [U] + switches undesigned add 35 nominal with no drawn
cell behind either. Only Int1 caps are a drawn footprint, and even that CC
array is geometry-only in CP004 (dummy ring untied, strap parasitics
unextracted; the CP003 non-CC connected array had Magic DRC 0 / LVS PASS /
ratio 1.99911 with PEX fringe, nominal ratio only, no mismatch qualification).

Unapproved adders not in the ledger [E]: AZ/CDS +9–15 kµm², ping-pong
+30–50 kµm². Either consumes most/all of the low-scenario headroom;
flicker architecture and area are one coupled decision.

## 3. Physically grounded reduction options (quantified only where sourced)

All savings [E], none layout-proven. Source: `mission/continuous-next-physical/
AFE_AREA_REDUCTION.md` (O1–O7), restated against the nominal ledger gap.

| # | Option | Saving [E] | Physical basis / risk / evidence needed |
|---|---|---:|---|
| O2 | Cap-array dummy/perimeter sharing: shared dummy perimeter between abutting channel arrays, Int1+Int2 in one CC array, or edge-only dummies where guard ring gives the environment | 12.7 / 20.3 / 25.4 kµm² at 25/40/50% recovery of ≈50.8 kµm² dummy overhead | Largest certain pool, **highest matching risk**: ratio/gradient error enters gain/energy accuracy directly; shared perimeter couples channel gradients (SRAM thermal north). Full dummy deletion (50.8) is a ceiling, not an option. Sharing *functional* Cs/Cf between channels rejected (simultaneous sampling). Needs shared-array layout DRC/LVS/PEX, ratio + mismatch MC vs unshared, identical conditions. |
| O5 | Guard/routing discipline: one continuous substrate ring + shared rings between abutted slices, star nb/pb + shielded phi channels, upper-metal trunks over cap arrays | ≈8–11 / 13–19 / 21–30 kµm² at 3/5/8 points of subtotal | Second-largest pool. Void if PDK latch-up/well rules force per-block rings — rules are [U] until layout-manual extraction. Shared guard = shared substrate return (comparator/digital noise, channel crosstalk). |
| O3 | Decap sharing / MOS decap under routing or beside cap arrays | 5.4–15.0 kµm² (30–50% of line) | Overlaps O5 (count once). nb noise/PSRR degrade if local decap shrinks; phi coupling into bias needs shielding that eats the saving; MOS-decap oxide/leakage at 3.3 V [U]. |
| O4 | OTA cell folding to ~180 µm strip height, shared n-wells Int1/Int2, abutted channel slices | ≈11.3 kµm² if multiplier 4.0×→3.5× (each 0.1× = 2.26 kµm²) | Really "avoid the high end", not a saving vs low end. Must preserve CC pairs/mirror interdigitation or offset-σ evidence is void; narrower fingers = schematic change + re-verify. Needs OTA cell layout DRC/LVS/PEX + extracted SC/PM/SNDR/offset-MC. |
| O1 | REG replica bias deletes Rnb/Rpb (owner-gated, recentring pending, not adopted) | +1.5–6.4 kµm² net vs ppolyf_u_1k baseline; +22.5–48.4 only vs 350 Ω/sq baseline | Large lever **only** if 350 Ω/sq was the real baseline — unrecorded, do not book the large figure. Value vs 1k baseline is electrical (tolerance/tracking failure classes deleted [M]), not area. Replica↔OTA matching discipline required or MC estimate void. |
| O6 | Lay out bandgap / comparator / switches first to retire [U] | unquantified, either direction | Not a saving; converts ±tens of kµm² uncertainty into a number. Cheapest way to learn whether O2/O5 matching risks are needed at all. Bandgap PNP/resistor folding, guard/decap sharing with bias_gen are plausible sub-levers [P]. Sequencing only, when layout gate opens. |
| O7 | Keepout renegotiation (owner + freeze/A0 impact) | arithmetic: nominal needs +40.2 µm strip height at 1650 µm width, or +331 µm width at 200 µm height; reserve target needs +60.2 µm height | Closes gap by moving the constraint into SRAM/logic floorplan; must be decided with the freeze decision, not after layout. Not an AFE saving. |

Stacks (haircut for overlap, [E]) vs **nominal** gap 66.25 / reserve gap
99.25 kµm² — note these stacks were originally stated vs the 0.36 mid:

- Conservative 22–31: residual gap 35.3–44.3 (reserve 68.3–77.3) — does not close.
- Moderate 35–48: residual 18.3–31.3 (reserve 51.3–64.3) — does not close.
- Aggressive 60–95 (rests on 350 Ω/sq baseline + highest matching/latch-up
  risk): residual −28.8…+6.3 — closes keepout only at its top end, still
  short of reserve by 4.3–39.3.

**Reading:** on the reconciled nominal ledger, no documented stack credibly
closes the gap; closure needs some combination of (a) baseline restatement
proving real routing/multiplier overlap, (b) [U] blocks (O6) landing low,
(c) O2+O5 matching/latch-up risks proven by extracted A/B evidence, or
(d) O7 keepout renegotiation. AZ/CDS or ping-pong adders reopen the gap.

## 4. Physical verification state (what layout evidence actually exists)

- Mirror/bias IP cells only, Magic DRC 0 + netgen LVS PASS (unique):
  W60/L2 ABBA mirror 1,360 µm² (mission003); wide-swing cascode mirror
  4,449 µm² → compact two-row 3,560 µm², cap/R-PEX (mission004–006);
  mission007 gensplit cascode 3,527 µm², pmirror ratio 1,604 µm², rset
  snake 991 µm², combined R-PEX err +0.238%. Servo opamp / bandgap / trim
  layout **not done**; untrimmed-R FAIL retained.
- Cap arrays: CP003 connected array DRC0/LVS/ratio as §2; CP004 CC Int1
  geometry-only. No OTA cell, comparator, switch, bandgap assembly, or
  3-channel AFE assembly layout/DRC/LVS/PEX evidence in audited sources.
- **KLayout foundry DRC BLOCKED** (deck/tool mismatch crash, reproduced
  mission003–007; exact ≥0.30.9 side-by-side package identified, install
  owner-gated, not installed). Magic DRC 0 ≠ foundry signoff on every row.
  R-PEX exists for mirror cells; EM/IR, latch-up, antenna, density/fill
  closure NOT_RUN/unproven.

## 5. Routing state — evidence

Preserved run `RUN_2026-12-19_20-23-14`, step 44 DRT (LibreLane 3.0.17 /
OpenROAD `e1af4a192d`, gf180mcuD `354ca965…`, seed 42 hardcoded in
LibreLane `drt.tcl` — CP002 correction to M2's "no seed" — DRT_THREADS=4,
DRT_OPT_ITERS=12, DRC report/iter on, snapshots off). Netlist is **stale**:
pre-overlay-fetch-mux and pre-CIC-saturation-fix; evidence applies to
floorplan/density only, not the current design. Freeze candidate
`CP005-FREEZE-CANDIDATE-1` (`7ed375ae…b166f`) remains **unsigned**
(`cp006_freeze_a0/OWNER_CONFIRMATION_FORM.md`); A0 not launched (reserved).

Verified trajectory (DRT-0199, preserved log + `chip_pads.drc-1..4.rpt`):
iter0-recheck 10,355 → iter1 3,353 → iter2 2,806 → iter3 403 →
**iter4 259**. The reported 231@iter5 is absent from every preserved
log/report: **UNVERIFIED, retired — do not cite.** Every resume reproduced
iter0 exactly (deterministic on this state); resumes died to VM restarts,
each restart re-routing from iter0 (no true DRT checkpoint restore in
OpenROAD — CP002 bounded tests: split-phase preserves wires but re-enters
iteration 0 and degrades trajectory, 61→55→55→55 vs 61→56→35 on the
congested test; equivalence vs 259 not proven).

Iter4 = 259 breakdown (`parallel/M2_ROUTING_BASELINE.md`,
`cp002/eda/evidence/routing_evidence.json`):

- Type: Short 189 (73%), Metal Spacing 57 (22%), SpacingRange 11, NS Metal 2.
- Layer: Metal2 192 (74%), Metal3 67 (26%), Metal4/5 zero.
- Zones (bbox centres, overlapping): south y<600: 98 (38%), of which
  keepout-edge band y575–590: 89 (34%, 86 at y≈580–583); east x>2669: 97
  (37%), NE tile alone ~70–73 (27–28%); interior/other 64 (25%).
- Nets: 151 unique; **117/259 (45%) involve VDD/VSS** (VDD 87, VSS 30
  mentions), NE-concentrated (net1638/net1640/net1203/net1208 class);
  obstruction-sourced only 13.
- Evolution iter1→4: east 804→97, interior 2218→64, but keepout-edge
  116→89 and VDD/VSS share 5%→45%. GRT congestion ≈0 (final usage
  M2 34.6%, M3 36.0%, M4 13.9%, M5 14.7%); placement density target 35%
  auto-raised to ~47% minimum-feasible (keepout + 20 SRAM macros shrink
  free area); east strip only ~251 µm wide with LCD pads + PDN ring/straps.
  ODB correlate (CP003 read-only inspection): 4,643 insts yMin<600 µm,
  347 insts in y575–590 band; SRAM row sits exactly on keepout top edge
  (macros y=580; M2/M3 obstructions over keepout and macro interiors).
  PDN: SRAM tab vias proven (≥122 VDD/144 VSS per macro, 5az), but PSM
  still flags abstract-internal shapes — not a PDN/EM/IR pass.

## 6. Routing root cause (ranked; evidence vs inference separated)

1. **Structural low-metal pin-access/local tail, not global capacity** [M]:
   GRT ≈0 congestion, M4/M5 clean, 73% shorts on M2/M3. More DRT
   iterations alone may plateau >0 — keepout-edge and PDN shares barely
   moved iter1→4 while diffuse congestion cleared. Convergence to 0 is
   plausible from the iter2→4 trend but **not proven**.
2. **South keepout-edge geometry** [M correlate, cause inferred]: M2/M3
   obstruction boundary at y=580 abuts SRAM row + logic strip with 347
   insts in the edge band; 86 violations sit on that line. Detour/pin-access
   squeeze at the obstruction edge is the leading hypothesis; obstruction-
   sourced count is only 13, so it is congestion-at-the-edge, not direct
   obstruction shorts.
3. **NE/east PDN strap-vs-signal shorts** [M]: 45% VDD/VSS involvement,
   NE tile 27–28% of tail, narrow east strip + ring/straps + LCD pads.
4. **Density pressure** [M]: ~47% minimum-feasible vs 35% target leaves
   little local reroute slack; fanout-20 repair buffers (3,593 after 5at
   bundle) add pin-access load. (5at bundle already fixed the earlier
   GRT edge-tile/DRT-0218 failure: congestion 17,533→0, wirelength −7.1%.)
5. **Process, not router quality, as schedule bottleneck** [M]: VM restarts
   + no DRT checkpoint restore ⇒ hours lost per restart; the 231 loss was
   a log-preservation failure. Any campaign must persist per-iteration
   reports/logs before reporting numbers, enable `DRT_SAVE_SNAPSHOTS=1`
   as restart insurance (not continuation), and treat split-phase
   boundaries as re-baselining points.

## 7. Next bounded experiment (planned, NOT executed; owner-gated)

**A0 probe** per `cp006_freeze_a0/A0_ROUTING_EXPERIMENT_PLAN.md` — launch
only on signed freeze form + `qualify_env.sh` PASS (KLayout BLOCKED, so A0
acceptance excludes KLayout DRC). First current-netlist evidence; probe
success = bounded evidence captured, **not** convergence.

- Frozen: candidate hash re-verified at launch (any diff aborts); byte-copy
  of `pnr/config.yaml`, sole permitted diff `DRT_OPT_ITERS 12→2` recorded
  as unified diff; die/core/keepout, density 35%, fanout 20, CTS NDR,
  GRT adj `[0,0.5,0.5,0,0]`, PDN, 20 SRAM fixed, SDC, PDK, tool versions
  identical; no seed added (flow's 42 recorded); frozen originals never
  edited in place.
- Hard cap 240 min wall (preflight 15 / synth-place-CTS-GRT 105 / DRT
  iter0 60 / iter1 45 / evidence 15), ≥20 GB free disk [P]; stage-cap
  breach = BLOCKED/timeout with evidence persisted, not non-convergence.
- Early stop: hash/env failure; GRT congestion ≠0; iter1 ≥ iter0 (no
  trend — do not grind); any cap breach; VM restart/crash (persist, no
  auto-resume as continuation); disk <5 GB [P].
- Evidence: `evidence.json` all fields mandatory (hashes of config diff,
  DRC reports, ODB snapshots after GRT + iter1, logs, netlist/DEF);
  violations per iteration by type/layer/region (south-keepout edge, SRAM
  rows, east strip, elsewhere separated), unrouted, connectivity, density
  achieved, post-CTS STA. Never claim continuation of 259; never cite 231.
- Then, only as A0 geography directs, **one variable each, separately
  budgeted** (A1–A4 never stacked, none authorized by A0): A1 SRAM halo
  20 µm + row shift north (if keepout-edge/SRAM-row dominant); A2 allow
  Metal3 keepout crossing, Metal2 blocked (if detour congestion dominant
  and A1 insufficient); A3 east-strip density relief (if east dominant);
  A4 Metal4/5 promotion for named tail nets (small residual tail). If A0
  trend is strong and geography diffuse, alternative is full 12-iter run
  of A0 config, separately budgeted. If no trend, report geography first.
- Campaign acceptance (none met): 0 DRT violations, 0 unrouted,
  connectivity clean, multicorner post-route STA ≥0, Magic+KLayout DRC
  incl. density/fill, netgen LVS, antenna, EM/IR within limits.

Offline prep that needs no gate (paperwork only): restate AFE area baseline
(resistor type, bias-line contents, routing/multiplier overlap); PDK
guard/well/latch-up/resistor/decap rule-extraction checklist bounding
O3/O4/O5; keep A0 preflight dry-run current. Layout of [U] blocks (O6),
OTA cell (O4) and cap-sharing A/B (O2) wait for the layout gate; each
acceptance = identical-condition extracted sim vs baseline (SC ≤500 µV,
PM ≥28°, SNDR-est f0 ≥85 dB, offset/ratio MC, nb noise/PSRR), FAILs retained.

## Sources audited

`pnr/config.yaml`, `pnr/PNR_RESULTS.md`, `pnr/PAD_RESULTS.md`;
`recovery/parallel/M2_ROUTING_BASELINE.md`;
`recovery/cp002/eda/CP002_EDA_ROUTING_ANALOG_REPORT.md` +
`evidence/routing_evidence.json`;
`recovery/cp003/analog/CP003_ANALOG_ROUTING_REPORT.md`;
`recovery/cp004_analog_pd/ANALOG_PD_SECURITY_PRODUCT_CP004.md`;
`recovery/cp005_digital/DIGITAL_FREEZE_ROUTING_CP005.md`;
`recovery/cp006_freeze_a0/{CP006_FREEZE_A0_PREP,A0_ROUTING_EXPERIMENT_PLAN,
OWNER_CONFIRMATION_FORM}.md`;
`recovery/mission/continuous-layout-ip/{area_ledger.py,results.json,REPORT.md}`;
`recovery/mission/continuous-next-physical/AFE_AREA_REDUCTION.md`;
`recovery/mission/day2-prep/PHYSICAL_PLAN.md`;
`recovery/mission/continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`;
`recovery/mission/continuous-c7c8/P4_AFE_FLOORPLAN_033MM2.md`;
`recovery/mission00{3,4,5,6,7}/EXECUTIVE_REPORT.md`,
`recovery/mission007/physical/REPORT.md`;
`recovery/smrecovery008/BLOCKER_REGISTER.json` (SM-P0-AFE-AREA,
SM-P0-ROUTING, SM-P0-FOUNDRY-DRC).
