# SM-RECOVERY-009 — Physical workstream (AFE ledger / placed pilot / routing)

**Offline only: 0 sims, 0 EDA/layout/routing runs, no git push.**
Labels [M] measured/file-verified · [E] estimate · [P] proposal/sensitivity ·
[U] unknown. Replay: `python3 placement.py` (regenerates `ledger.json`,
`placement_coordinates.json/.csv`, `placement.svg`, `experiment_matrix.json`).

**Verdicts: AFE fit FAIL at nominal (0.3969 vs 0.330 mm² keepout); placed
pilot FAIL east-overflow even at the area lower bound; routing convergence
FAIL/unproven (259 iter4 preserved, 231 retired unverified); foundry DRC
BLOCKED. No fit, convergence, adoption, freeze or signoff claim.**
Reserved unchanged: RTL freeze signing / A0 launch, F5/REG adoption,
spec/amplitude change, KLayout install, foundry send, tapeout.

Sources: `smrecovery008/afe_routing_physical.md` + `BLOCKER_REGISTER.json`,
`mission008/physical/{REPORT.md,results.json}`, `mission007/physical/results.json`,
`mission/continuous-layout-ip/{area_ledger.py,results.json}`,
`continuous-next-mission/task3-4/{REPORT.md,generate.py}`,
`cp002/eda/evidence/routing_evidence.json`, `cp006_freeze_a0/` A0 plan.

## 1. AFE area — normalized ledger and reconciliation

Frame [M]: south keepout `[380,380]–[2030,580] µm` = 1650×200 µm =
**330.0 kµm² (0.330 mm²)**; M2/M3 routing obstructed over it, M4/M5 left for
PDN/top crossing. Usable height ~180 µm after 10+10 µm guard/rails [E/P] ⇒
**usable 297.0 kµm²**. The prudent reserve target (keepout −10% [P]) is also
297.0 — same number, different reasons (geometry vs policy); meeting usable
leaves zero ECO reserve. They are reported separately throughout.

Normalization rules (this restatement): (i) exact Int1 (154×156=24.024k/ch
[M], not 24.0) and exact OTA (6×3,766 µm² gate [M] × multiplier [E]);
(ii) **no routing/multiplier overlap credit booked** (overlap=0) until a
drawn cell proves it — sensitivity only; (iii) verified Mission007/008 cells
subsumed in bandgap/bias rows, never added on top; (iv) no saving (O1–O7)
subtracted from this baseline.

| Block (kµm², ×3 where per-channel) | Low | Nominal | High | Label |
|---|---:|---:|---:|---|
| Bandgap + reference (shared) | 75.0 | **75.0** | 75.0 | [U] point, no layout |
| Bias gen + replica/regulated incr. (shared) | 2.0 | 11.0 | 20.0 | [E] |
| Decap supply+bias local (shared) | 18.0 | 24.0 | 30.0 | [E] |
| Int1 cap array ×3 | 72.072 | **72.072** | 72.072 | [M] drawn |
| Int2 cap array ×3 | 18.0 | 27.0 | 36.0 | [E] |
| OTA ×6 | 56.490 | **73.437** | 90.384 | [E] gate×2.5/3.25/4.0 |
| Comparator ×3 | 10.0 | 15.0 | 20.0 | [U] |
| Switches + level shifters ×3 | 10.0 | 20.0 | 30.0 | [E] undesigned |
| Subtotal | 261.562 | 317.509 | 373.456 | |
| Routing/guard/separation | 52.312 (20%) | **79.377 (25%)** | 112.037 (30%) | [E] of subtotal |
| **Total kµm² (mm²)** | **313.874 (0.3139)** | **396.886 (0.3969)** | **485.493 (0.4855)** | |
| Gap vs keepout 330.0 | −16.126 | **+66.886 (+20.3%)** | +155.493 | |
| Gap vs usable/reserve 297.0 | +16.874 | **+99.886** | +188.493 | |
| Stated old roll-up | 310 | 360 | 420 | [E] 0.31/0.36/0.42 |
| Raw sum − stated | +3.874 | **+36.886** | +65.493 | defect |

(Rounding-only delta vs SM-RECOVERY-008's 313.2/396.25/484.9: exact Int1/OTA
adds +0.64k nominal. The 0.3962 in the blocker register and 396.886 here are
the same ledger; 396.886 is the normalized figure going forward.)

**Reconciliation of 0.360 vs 0.3969 vs 0.330 vs 0.297.** Forcing the raw sum
onto the stated roll-up via routing-overlap credit requires overlap of
7.4% (low) / 46.5% (nominal) / 58.5% (high) — inconsistent, so the stated
0.31/0.36/0.42 is a compressed judgment range (not-all-extremes-simultaneously
plus unstated overlap), not a sum. It must not be used as a baseline for
subtracting savings. Nominal overlap sensitivity [P]: 0%→396.886,
25%→377.042, 50%→357.198 (≈ stated mid), 75%→337.353, 100%→317.509.
Fitting the **keepout** by accounting alone needs **84.3%** of the entire
routing/guard line to already be inside the OTA multiplier — not credible.
Fitting **usable/reserve** by accounting alone is impossible: even 100%
overlap leaves subtotal 317.509 > 297.0. Height binds independently:
nominal subtotal alone exceeds usable strip area by 20.509k.

Largest nominal contributors: routing/guard 79.377 (20.0%), bandgap 75.0
(18.9%, [U]), OTA×6 73.437 (18.5%), Int1 72.072 (18.2%, [M]) — 75.6% of total.
Uncertainty sits where evidence is weakest: bandgap [U] alone exceeds the
whole keepout gap; comparator [U] + switches undesigned = 35.0k with no drawn
cell. Sensitivities not booked: bandgap at its 140k planning-range top
(task3-4 [E]) ⇒ nominal total 478.136k; AZ/CDS +9–15k, ping-pong +30–50k
(unapproved flicker adders, before routing fraction) reopen any closure.

### Double-count audit (full table in `ledger.json:audit.double_count_audit`)

1. **OTA multiplier vs routing/guard** — real overlap, unquantified; no credit.
2. **Int1 dummy ring** is inside the drawn 24.024k/ch; the ~50.8k dummy pool
   (Int1+Int2) and any O2 sharing recovery (12.7–25.4k [E]) must not also be
   taken from the guard line.
3. **Bandgap poly vs bias row vs REG (O1)** — poly floor 61.256k (R1 114 +
   R2 1,072 + XRpb 2,864 + XRnb 3,264 + Rseed 8,000 µm × 4 µm [M-class deck
   geometry] + PNP 1.0k) already includes Rnb/Rpb; REG deletes them but adds
   a replica; resistor baseline (350 vs 1k Ω/sq) unrecorded and bias-row
   resistor inclusion ambiguous ⇒ no O1 area saving booked.
4. **Verified cells vs bandgap+bias rows** — product verified cells total
   **19.548k** (trim_rset 9.050 + ws_cascode 3.527 + comp_rc 2.184 +
   clamp_valid 1.681 + pmirror 1.604 + servo_amp 1.501; Magic DRC 0
   hier+flat, netgen LVS PASS unique, cap+R PEX; KLayout BLOCKED) plus
   poly/PNP floor 62.256k = **81.804k vs bandgap+bias nominal allowance
   86.0k**, before serpentine pitch/spacing, guard, bias replicas, trim
   OTP/POR. The shared rows are plausibly **low**, not padded. Adding cells
   atop rows double-counts; ignoring them understates the floor.
5. **Duplicates excluded**: `diffpair_nmos` (1.501k, standalone duplicate of
   servo pair) and `rset_snake` (0.991k, superseded by trim_rset).
6. **Naming trap**: `comp_rc` is Miller compensation RC, **not** the ADC
   comparator — comparator 15.0k nominal remains [U].
7. **Decap (O3) vs guard/routing (O5)** savings overlap; count once, none booked.
8. **Bias-row repricing risk**: C05 bias_gen gate 1.571k ×6 = 9.426k gate
   alone vs 11.0k layout allowance (multiplier ≤1.17) — REG adoption reprices
   this row upward [flagged, not booked].

### Multipliers

OTA: gate 3,766 µm² ea [M] × 2.5/3.25/4.0 [E] = 9.415/12.240/15.064k ea.
Cross-check: servo_amp gate 255 µm² (W20/L2×2 + W20/L4×2 + tail W10/L1.5)
→ layout 1,501.4 µm² = **5.89× gate**, but that is small-cell fixed overhead
(guard/buses/CC dummies = 1.246k); OTA at 2.5× already allows 5.649k overhead
per OTA. This neither proves 2.5–4.0× optimistic nor proves it sufficient for
a CC input pair + well separation folded to 180 µm height — only a drawn OTA
cell (O4/O6) settles it. Cap arrays carry no multiplier (drawn footprint);
trim_rset area is resistor-dominated (multiplier n/a, uncompacted).

## 2. Placed pilot in the 1650×200 µm strip

Script-generated (`placement.py`, checker-verified 0 overlaps;
coordinates in `placement_coordinates.json/.csv`, drawing `placement.svg`).
Guard bands 10 µm top/bottom [P], usable y∈[10,190], separation 5 µm [P].

**P1 — verified/drawn only (partial floor).** Int1×3 at drawn 154×156 plus
the six product verified cells at true GDS bbox dims, largest-first shelf:
width **956.7 µm, overflow 0**, placed area **91.620k** (27.8% of keepout,
30.9% of usable), max macro height **156 µm** (Int1; next trim_rset 83.03).
Coordinates (x,y,w×h µm): int1_V (0,22,154×156), int1_I (159,22), int1_N
(318,22), trim_rset (477,58.5,109×83.03), ws_cascode (591,83.7,108.2×32.6),
comp_rc (704.2,79.4,53×41.2), clamp_valid (762.2,83.7,51.5×32.64),
pmirror (818.7,90.8,87×18.44), servo_amp (910.7,83.7,46×32.64).
**Not a fit**: OTA×6, bandgap core, comparator, switches, Int2, decap and
all routing are absent — the unplaced nominal remainder is ~305k vs 205.4k
usable area left. P1 only proves the verified floor itself is strip-height
compatible (every verified cell ≤83 µm tall).

**P2 — full nominal shelf (minimum-width).** Shared blocks, then V/I/N
slices, routing allowance as explicit in-strip rect; abstract blocks at full
180 µm usable height (minimum width for area), Int1 drawn, verified cells
subsumed in bandgap/bias (not additive). Channel slice = 424.8 µm wide
(Int1 154 + OTA-pair 135.99 + Int2 50 + comp 27.78 + switches 37.04 + gaps);
OTA-pair rect 135.99×180 ⇒ per-OTA ~67.9×180, aspect 2.65 [E] if folded to
strip height. Key coordinates: bandgap (0,10,416.67×180) [U], bias
(421.67,10,61.11×180), decap (487.78,10,133.33×180), int1_V (626.11,22),
… int1_N (1485.73,22,154×156) is the last block inside the strip;
ota_pair_N starts x=1644.73 and crosses the east edge.

| P2 metric | Value |
|---|---:|
| Blocks shelf width (with 5 µm seps) | **1,910.54 µm → east overflow 260.54 µm** |
| Blocks width, zero separation (task3-4 comparable) | 1,825.54 µm → overflow 175.54 µm ✓ reconciles |
| Routing/guard rect | 440.98×180 µm (79.377k, 25% of subtotal) |
| Total shelf with routing in-strip | **2,356.52 µm → overflow 706.52 µm** |
| Area lower-bound width (396.886k/180, perfect packing, no gaps) | **2,204.92 µm → overflow 554.92 µm** |
| Required gross height at 1650 µm width (area bound + guards) | **260.54 µm** (task3-4 expanded frame 266 with aspects/gaps) |
| Max macro height | 180 µm abstract (cap) / 156 µm drawn Int1 / 83.03 µm verified |
| North overflow | 0 (height fits by construction; width/area fails) |
| Overlaps | 0 (checker) |

**Feasibility verdict: FAIL, packing-independent.** The area lower bound
alone overflows by 554.9 µm of width (or needs +60.5 µm gross height);
no floorplan cleverness inside 1650×200 closes a 66.9k area gap. Routing
over-block (M4/M5) instead of in-strip removes the 441 µm rect but leaves
260.5 µm blocks overflow and buys coupling/shielding risk [U] over cap
arrays. Closure needs (a) proven overlap/restatement, (b) [U] blocks
(bandgap/comparator/switches) drawn and landing low (O6), (c) O2+O5
matching/latch-up risks proven by extracted A/B, or (d) keepout
renegotiation (O7, owner+freeze: +40.5 µm height for keepout parity at
nominal area before reserve, +60.5 µm gross by the area bound incl. guards)
— none booked here. Documented saving stacks (conservative 22–31k, moderate
35–48k, aggressive 60–95k on the unrecorded 350 Ω/sq baseline) still do not
credibly close the normalized nominal gap (SM-RECOVERY-008 §3, unchanged).

## 3. Routing diagnosis — 259 violations, M2/M3 pin-access tail

Evidence [M]: preserved `RUN_2026-12-19_20-23-14` step-44 DRT (LibreLane
3.0.17/OpenROAD, seed 42 hardcoded, DRT_OPT_ITERS=12), **stale netlist**
(pre-overlay-fetch-mux, pre-CIC-fix — floorplan/density evidence only).
Trajectory iter0-recheck 10,355 → 3,353 → 2,806 → 403 → **259 iter4**;
231@iter5 absent from every preserved log/report: **UNVERIFIED, retired**.
Freeze candidate `CP005-FREEZE-CANDIDATE-1` unsigned; A0 not launched.

Iter4 anatomy: Short 189 (73%), Metal Spacing 57 (22%), SpacingRange 11,
NS Metal 2; **Metal2 192 (74%), Metal3 67 (26%), M4/M5 zero**; zones
(overlapping): south y<600: 98 (38%), keepout-edge band y575–590: **89
(34%, 86 at y≈580–583)**, east x>2669: 97 (37%), NE tile 73 (28%),
interior/other 64 (25%); 151 unique nets, **117/259 (45%) involve VDD/VSS**
(VDD 87, VSS 30; net1203/net1208/net1638/net1640 class NE-concentrated);
obstruction-sourced only 13. Evolution iter1→4: east 804→97, interior
2,218→64, but keepout-edge 116→89 and VDD/VSS share 5%→45%. GRT congestion
≈0 (usage M2 34.6%, M3 36.0%, M4 13.9%, M5 14.7%); placement density target
35% auto-raised to ~47% minimum-feasible (keepout + 20 SRAM macros); east
strip ~251 µm wide with LCD pads + PDN ring/straps; 4,643 insts yMin<600,
347 insts in the y575–590 band, SRAM row exactly on keepout top edge (y=580).

### Ranked causes (evidence vs inference separated)

1. **Structural low-metal pin-access/local tail, not global capacity** [M]:
   GRT ≈0, M4/M5 clean, 73% shorts on M2/M3. Diffuse congestion cleared
   iter1→4 while keepout-edge/PDN shares barely moved — more iterations
   alone may plateau >0. Convergence plausible, **not proven**.
2. **South keepout-edge geometry** [M correlate, cause inferred]: M2/M3
   obstruction boundary at y=580 abuts SRAM row + logic strip; 86 violations
   sit on that line but only 13 are obstruction-sourced ⇒ congestion/
   pin-access squeeze at the edge, not direct obstruction shorts.
3. **NE/east PDN strap-vs-signal shorts** [M]: 45% VDD/VSS involvement, NE
   tile 28% of tail, narrow east strip + ring/straps + LCD pads.
4. **Density pressure** [M]: ~47% min-feasible vs 35% target leaves little
   reroute slack; fanout-20 repair buffers add pin-access load.
5. **Process bottleneck** [M]: VM restarts + no true DRT checkpoint restore
   (split-phase re-enters iter0, degrades trajectory — CP002 bounded tests)
   + log-preservation failure (the lost 231). Persistence discipline is a
   precondition, not an afterthought.

### Bounded corrective experiments — PREPARED, NOT LAUNCHED

Full matrix in `experiment_matrix.json`. **A0/freeze remain owner-reserved**;
nothing below is authorized by this report, A1–A4/R1–R5 never stacked, one
variable each, separately budgeted, per-iteration DRC/log persisted before
any number is reported, never cite 231, never claim continuation of 259.

| ID | Single variable | Hypothesis / trigger | Cap & stop |
|---|---|---|---|
| A0 (reserved) | frozen config, only `DRT_OPT_ITERS 12→2` | first current-netlist geography; success = evidence, not convergence | 240 min hard; stop: hash/env fail, GRT≠0, iter1≥iter0, cap breach, VM restart |
| R1 keepout halo | placement halo y580–620 + SRAM row +20 µm north (A1 class) | 89/259 edge band = pin-access squeeze | 240 min, DRT≤4 iters; stop if south share not reduced vs A0 same-iter |
| R2 PDN promotion | named VDD/VSS tail straps → M4/M5 (A4) *or* east strap spacing — pick one | 45% VDD/VSS, M4/M5 spare (0 violations) | 240 min, DRT≤4; stop if PDN IR/EM screen regresses |
| R3 east density | east regional density cap / LCD pin-access keepout (A3) | 97/259 east, ~47% density | 240 min, DRT≤4; stop if interior growth > east saving |
| R4 M3 crossing | allow M3 over keepout, M2 blocked (A2) | detour congestion (only 13 obstruction-sourced) | only if R1 insufficient; AFE coupling review gate |
| R5 iter extension | identical A0 config, iters 2→12, snapshots on | 2806→403→259 trend vs plateau risk | separate budget; stop at <5%/iter ×2 same geography = plateau |

Campaign acceptance (none met): 0 DRT violations, 0 unrouted, connectivity
clean, multicorner post-route STA ≥0, Magic+KLayout DRC incl. density/fill,
netgen LVS, antenna, EM/IR within limits. Offline prep needing no gate:
keep A0 preflight/evidence template current, PDK guard/well/latch-up rule
extraction bounding O3/O4/O5, draw [U] blocks when layout gate opens (O6).

## Files

`report.md` (this), `ledger.json` (normalized ledger + audit + placement
summary), `placement.py` (generator+checker), `placement_coordinates.json/.csv`
(P1+P2 actual coordinates), `placement.svg` (P2 drawing),
`experiment_matrix.json` (A0/R1–R5 prepared-not-launched).
