# Mission028 parts2–4 — wider-Int1 layout, reserve definitions, bridge (offline, 0 sims, no push/zip)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Base: `mission027/layout/*` (geometry, ledger, checker), `mission027/power_bias/power027*`,
`mission027/CHECKPOINT.md`. Checker: `python3 check_layout028.py` (stdlib) reads
`geometry028.json`, writes `ledger028.json`, `checker_output.txt`, `placement028.svg`.
**Geometry PASS; area FAIL under both reserve definitions; no fit claim.
DRC/LVS/PEX: NOT_RUN. Actual simulations: 0.**

## 1. Wider-Int1 alternative placement (as given, reproduced exactly)

Frame 1650×275, 20 µm exclusion, usable y20..275 = 420,750 µm². Per channel
(x offsets 0/550/1100), rel. coords:

| Zone | x,y | w×h | µm² |
|---|---|---:|---:|
| Int1 OTA core125 (wide) | 10,20 | 181×87 | 15,747 |
| Trim envelope (027 32×92, +41 east) | 197,20 | 32×92 | 2,944 |
| Int2 OTA (retained) | 235,20 | 140×87 | 12,180 |
| Decap/Cnb | 385,20 | 120×67 | 8,040 |
| Switches | 375,120 | 100×67 | 6,700 |
| Int1 cap | 10,119 | 154×156 | 24,024 |
| Int2 cap | 180,185 | 100×90 | 9,000 |
| Comparator | 290,185 | 70×71 | 4,970 |

Shared trim ref+Rset 60×40 at (1015,210) = 2,400. Four routing overlays copied
unchanged from `geometry027.json` revised_x3 (checker-asserted identical):
south trunk (0,0,1650×20), nb trunks (548,20,4×255) and (1098,20,4×255),
pb_trim_p trunk (150,112,1380×3).

**Verified (checker, mutations overlap/overlay/OOB all rejected): 25 boxes,
placed gross 253,215 µm², all contained in usable, zero box–box overlaps,
zero box–overlay area intersections** (edge touches only: boxes at y20 on the
south trunk, trim tops y112 on the pb_trim_p trunk). Spare inside usable
167,535 µm² is *not* free area — unplaced demand (bandgap/bias/PGA/routing…)
exceeds it (§5). Placed gross is +10,701 vs mission027 (242,514) = 41×87×3,
exactly the Int1 widening; demand total is unchanged (§5, no credit).

**Int1 box vs demand:** 181×87 = **15,747 vs core125 layout demand 15,668.25,
spare 78.75 µm²/OTA (0.50%)**, gap Int1→trim **6 µm** (191→197), trim→Int2
6 µm (229→235). Demand trace [M027]: booked OTA 73,437/6 = 12,239.50 +
core125 layout delta 1,055×3.25 = 3,428.75. Caveat: ledger books the delta
routed, 4,286 ≈ 3,428.75×1.25, so routed Int1 demand is 16,525.50 — **778.50
more than the wide box if the 25% routing guard must live inside the box**
[U allocation]. The wide box places the unrouted layout demand with 78.75 to
spare; it does not prove pin escape, guard rings or internal routing fit.
Int1 stack 20+87+12+156 = 275, **slack 0 µm retained** — this is a horizontal
fix only, no vertical slack is created.

## 2. Device-level critical-pair / trim placement [P], nd routes

Proposal, not drawn layout; pin locations [P/U actual] as in mission027:

- **Critical pair / fold devices** at the Int1 east edge, common-centroid ABBA
  with dummy ends, same orientation, centroid on the y=60 symmetry axis;
  nd1c/nd2c pins at (191,78) and (191,42) — symmetric about y=60 — facing trim
  west-edge pins at (197,78)/(197,42). **nd routes 6 µm each, matched diff 0,
  ≤20 µm adjacency PASS [P]**, equal via count, ground-shielded in the 6 µm
  gap, no chop-clock routing in the gap or parallel to the pb_trim_p trunk.
- **Trim envelope** internal partition retained from mission027 (guard strips,
  mirror inputs 54 cells incl. dummies, sources 31+5 dummy, 93 steering
  switches, local decoder+register north, cell demand 1,022.76 + decoder
  950 [E/U] vs gross 2,944). **Residual:** in the retained partition the
  mirror-output/clamp band sits at the south edge (rel. y0..8), so nd pins at
  y42/78 do not align with the output cells; internal west-edge stubs would be
  length-mismatched. Device-level placement therefore requires a re-tile —
  mirror outputs L/R on the west edge aligned to y42/78 symmetric about y=60,
  diode inputs immediately east, D dummy on-axis/south, sources/switches
  east/north, decoder north with 6 code lines + pb_trim_p spur entering over
  the y112 trunk — and a checker rerun of the exact partition before any
  drawn-layout claim. Area demand is unchanged by the re-tile assumption;
  no credit taken.
- Shared ref+Rset spur south from (1015..1075,210) to the y112 trunk runs in
  the x1025..1110 gap (east of ch1 switches, west of ch2 Int1 cap): clear of
  all boxes [P route, U shielding].

## 3. Decoder 93-line bottleneck: 28 µm → 11 µm funnel

Local decoder is still required (only 6 code lines enter the envelope:
3 µm channel at 0.4 µm pitch [P] = 7/layer → 1 layer). But inside the
envelope the 93 sel lines (+3 clamp +1 dis = 97) funnel from the 28 µm-wide
sel-distribution channel / decoder (28×34) into the **11 µm-wide steering-
switch array** (11×22, 9 cols): capacity floor(28/0.4) = 70/layer → 2 layers
at 28 µm, but floor(11/0.4) = 27/layer → **4 layers at the 11 µm bottleneck**
(93 and 97 lines alike; 4×27 = 108 capacity). That is exactly at the ≤4-layer
[P] rule with no spare for power/ground/shield tracks in the same funnel;
available metal layers here are [U]. Mitigations [P, unpriced]: widen switch
array / split decoder drivers east–west / stagger sel entry on two edges.
tru31 into the 15 µm source array: 37/layer → 1 layer, not a bottleneck.
Shared-decoder alternative remains rejected (93 lines through a 2 µm channel
= 19 layers, mission027).

## 4. SC routing penalty of the switches move

Switches moved (190,108) → (375,120) to clear the wide Int1/trim/Int2 row.
Edge gap Int1 cap (east edge x164) → switches (west edge): **211 µm vs 26 µm
in mission027, penalty +185 µm per SC route [P pins/U actual]**, ~8× longer.
Routes westward must also thread the y107..119 corridor (OTA tops y107, cap/
switch bottoms y119/120) already occupied by the pb_trim_p trunk y112..115,
leaving 5 µm + 4 µm sub-channels, or cross Int2-cap/comparator zones.
SC line count and clock/signal mix are [U], so corridor capacity and parasitic
penalty are unquantified — no sim, no credit/debit booked. This is the price
of placing core125 horizontally; it must be priced (drawn routing or PEX)
before the alternative is preferred over a taller keepout.

## 5. Reserve: both definitions, separated (mission027 mixed them)

Demand (mission027 revised ledger, unchanged by this rearrangement):
**451,286.28 µm²** (×3). Frame gross 453,750; usable 420,750.
Mission027 quoted reserve cap 408,375 (= 90% of *gross*) but parity
H324/W1967 (= 90% of *usable*) — two different definitions. Separated:

| Definition | Cap @1650×275 | Margin vs 451,286.28 | Min H (W1650) | H−1 margin | H margin | Min W (H275) |
|---|---:|---:|---:|---:|---:|---:|
| **A: gross90** 0.9·W·H | 408,375 | **−42,911.28 FAIL** | **304** | −1,331.28 | +153.72 | 1,824 |
| **B: usable90** 0.9·W·(H−20) | 378,675 | **−72,611.28 FAIL** | **324** | −1,331.28 | +153.72 | 1,967 |
| usable100 (ref) W·(H−20) | 420,750 | −30,536.28 FAIL | 294 | −836.28 | +813.72 | 1,770 |

H−1/H tested explicitly in checker (cap at minH−1 fails, at minH passes, area
parity only — placement at the taller H is not drawn, and H growth does not
by itself place routing guard, price Cnb/decoder/bandgap, or fix the SC
penalty). Width parity at H275 is the larger change in both definitions
(A: +174 µm width vs +29 µm height; B: +317 vs +49). Which definition governs
is an owner decision; under **either** definition 1650×275 FAILs.

×6 sensitivity (ledger only, demand 472,976.28): gross90 margin −64,601.28,
minH 319, minW 1,912; usable90 margin −94,301.28, minH 339, minW 2,061;
usable100 margin −52,226.28, minH 307. The wider-Int1 placement is ×3 only:
×6 trim2 envelope (465,20) would overlap decap (385..505,20..87), Int2 core125
overflow 3,488.25/OTA remains unplaced, Int2 nd route 135 µm adjacency FAIL
retained. No ×6 placement claim.

## 6. Congestion 227.01 reconciled; bridge, no unsupported credit

Mission027 congestion total 451,059.28 vs ledger 451,286.28, diff −227.01.
Reconciled exactly: congestion − ledger = placed 242,514 + headline unplaced
197,458 − envelope gross 8,832 − shared gross 2,400 − headline 428,967 =
**−227.00**, decomposing as booked-row vs placed-gross deltas: OTA boxes
73,080 vs booked 73,437 = −357; decap 24,120 vs 24,000 = +120; switches
20,100 vs 20,000 = +100; comparator 14,910 vs 15,000 = −90. The reported
−227.01 is a rounding artifact (exact congestion 451,059.275 minus rounded
ledger 451,286.28). Congestion is therefore **not** an independent lower
total; governing demand = max(ledger, congestion) = **451,286.28**, no credit.
Mission028 invariant: placed +10,701, unplaced core125 routed delta −10,701
(3,567/OTA now placed, 719/OTA routing guard remains unplaced), congestion
total unchanged 451,059.275, diff vs ledger still −227.00 exact.

**Bandgap 75,000 [U]** = verified ref cells subsumed 19,548 + **unexplained
55,452**. No part of the 55,452 is credited against any deficit; repricing
needs a drawn cell. (Hypothetical only: booking 19,548 would cut demand to
395,834.28 — unsupported, **not booked**.) Routing 79,377 = 25% of subtotal
317,509 [E] retained. Bridge from mission027 demand to Mission028 demand is
**zero**: wider Int1 re-places already-booked demand, switches/trim moves are
area-neutral, shared box retained gross. Excluded/unpriced as before:
Candidate B, Cnb delta (below), NVM/OTP retention, level-shift [U].

**Cnb:** decks carry 10 pF vs 2 pF ledger, Δ8 pF. Delta area =
**8,000 fF × count / density[fF/µm²]**, count sharing the nb trunk [U],
density [U] — unpriced, not in demand. Illustrative only [E/U]: count 3 at
1 fF/µm² = 24,000 µm² additional demand; count 1 at 1 = 8,000; count 6 at
0.5 = 96,000. Break-even density to hide the per-OTA delta inside the decap
host (8,040/ch) is 0.995 fF/µm², but that host is already booked for
decap + 2 pF Cnb [U split], so it is not free area. Freeze count+value+density
before any fit claim.

## 7. Pass/fail table

| Check | Result |
|---|---|
| 25 boxes contained, placed 253,215 µm² | PASS (geometry only) |
| Box–box overlaps | PASS (0) |
| Box–overlay intersections | PASS (0 area; edge touches listed) |
| Int1 box 15,747 vs layout demand 15,668.25 | PASS, spare 78.75 (thin) |
| Int1 box vs routed demand 16,525.50 | FAIL/UNRESOLVED −778.50 if guard inside box [U] |
| nd routes 6/6 µm, matched, adjacency | PASS [P pins/U actual]; trim re-tile required |
| Decoder sel funnel 28→11 µm | CONDITIONAL: 4 layers exactly at [P] limit, layers [U] |
| SC routing (switches move) | PENALTY +185 µm/route, corridor [U], unpriced |
| Stack slack | 0 µm (retained) |
| Area usable100 / gross90 / usable90 | FAIL −30,536.28 / −42,911.28 / −72,611.28 |
| ×6 placement / Int2 nd adjacency | FAIL retained (ledger sensitivity only) |
| DRC / LVS / PEX | **NOT_RUN** |

Next: owner picks governing reserve definition (A H304 vs B H324 parity) and
keepout change; freeze decoder cell + Cnb count/density; reprice bandgap drawn
cell; re-tile trim envelope for nd alignment; price SC corridor. In that
order. Production/freeze/POR42/foundry gates unchanged.
