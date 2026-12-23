# Mission027 part1+2 — layout only (offline, 0 sims, no push/zip)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Base: `mission026/` (smart cd7d79e, AEIC 5ee1176 per task), incl.
`mission026/layout/*`, circuit decks (Cnb, ota_chop/ota_static, trim
instances), and `mission025/circuit/candidate_A_trim_dac.spice`.
**No fit claim: area FAIL ×3 and ×6 at 1650×275. DRC/LVS/PEX: NOT_RUN.**
Checker: `python3 check_layout027.py` (stdlib) reads `geometry027.json`,
writes `ledger027.json`, `checker_output.txt`, `before_after.svg`.

## 1. Why mission026 geometry is rejected (failing-first)

Mission026 trim bank 24×72 tile-sums exactly to 1,728 — and that sum
check alone is a **false-pass**. Its diode-bus rect is 18×8 = **144 µm²**
but the three m16 diode inputs alone are 48 × 0.6×6 = **172.8 µm² gate**:
shortfall **28.8 µm²/bank before** source/drain contacts, spacing,
wells, taps or routing. A rect smaller than the gate it must contain is
impossible regardless of layout factor. Its 2 µm sel channel also fails
routing access (§3). The checker therefore validates, per subrect:
assignment completeness/uniqueness/dummies, rect ≥ netlist gate,
rect ≥ cell-pitch demand, exact partition (overlap + coverage, not
tile-sum alone), containment, contact-row pitch, channel capacity.
Original 026 bank: **REJECTED** (diode 144 < 172.8, shortfall 28.8;
cell-pitch demand 466.56; sel channel 19 layers).

Mutations on the revised envelope, all **REJECTED** (checker-asserted):
M1 missing dummy (mirror_inputs_L dummies removed), M2 duplicate
assignment (Xtr_u0 twice), M3 overlap with identical tile total
(decoder shifted into sel channel, 56 µm² overlap, sum unchanged),
M4 out-of-bounds subrect, M5a inadequate contact access (long-cell
pitch 6.0 = L only, no S/D contact rows), M5b inadequate routing
access (93 wires forced into 1 µm channel → 47 layers).

## 2. Cell-pitch demand model [P] and 24×72 reallocation attempts

Unit elements from netlist [M]: long unit w0.6/l6 (sources, mirror
in/out), switch unit w0.6/l0.5 (steering, clamps). Pitch rules [P],
not foundry DRC: long cell 1.2 × 7.2 = 8.64 µm² (W+0.6 spacing/tap
share; L+0.6+0.6 S/D contact rows), switch cell 1.2 × 1.7 = 2.04 µm².
Assignments incl. dummies: **31 PFET sources + 5 dummy** (6×6 array),
**48 mirror-input units (16×3 L/R/D) + 6 dummy** (2/bus),
**93 steering switches**, mirror outputs 3 (L/R/D-dummy) + 2 dummy,
clamps m2×3 = 6. Cell demand = 36×8.64 + 54×8.64 + 93×2.04 + 5×8.64
+ 6×2.04 = **1,022.76 µm²/OTA**.

24×72 = 1,728 attempts, both FAIL:
- **Local decoder**: 1,022.76 + decoder/register 950 [E, mission025
  high case] = **1,972.76 > 1,728, shortfall 244.76 before** any
  guard/tap/routing channel. No reallocation inside 24×72 can fix a
  demand that exceeds gross.
- **Shared decoder**: register-only fits area, but 93 sel wires must
  enter through the channel: 2 µm at 0.4 µm pitch [P] = **5/layer →
  19 layers** (rule ≤4 [P]). Widening to 9.6 µm for 4 layers steals
  array width and still leaves the diode rect to enlarge. Shared
  decoding as drawn is not credible; **local decoder is required**,
  with only **6 code wires** (sign+5 mag) entering the bank:
  3 µm channel at 0.4 pitch = 7/layer → **1 layer**.

Caveat: 950 decoder/register is an [E/U] allowance, not a drawn cell;
envelope size is conditional on it. Decoder cell freeze is the
cheapest area decision available (lower bound gross ≈ 1,639 + decoder
allowance under these pitch/guard/channel rules).

## 3. Revised envelope 32×92 = 2,944 µm²/OTA [P]

Exact partition (checker-verified, rel. coords in `geometry027.json`):
tap/guard strips 2×92 ×2; outputs+clamps 28×8 (nd pins west edge);
bus channel 28×2 (L/R/D + clamps, 6 wires); mirror inputs 22×22
(54 cells, 18×3 array = 21.6×21.6, demand 466.56, gate 172.8 — the
28.8 shortfall is absorbed here, §5); code channel 3×22 (6 wires,
1 layer); pb/vdd trunk channel 3×22; tru channel 28×2 (31 wires);
PFET sources 15×22 (36 cells 12×3 = 14.4×21.6, demand 311.04);
source/switch channel 2×22; steering switches 11×22 (93 cells 9×11,
demand 189.72); sel distribution channel 28×2 (93 local wires across
28 µm = 70/layer → 2 layers); local decoder+register 28×34 = 952 ≥
950 demand. Validation errors: **[]** under the §2 rules. This is a
dimensioned placement envelope, not drawn layout; DRC/LVS/PEX NOT_RUN.

## 4. Dimensioned placement: Int1×3 core125+A, Int2×3 retained, ×6 sensitivity

Frame 1650×275, usable y20..275 = **420,750**, reserve-90% **408,375**
(20 µm exclusion, reason [U]). Per channel (offsets 0/550/1100):
Int1 OTA core125 140×87 at (10,20); **trim envelope 32×92 at (156,20)**
replacing 026 bank+register (nd route 6 µm matched, diff 0, ≤20 µm
adjacency [P pins/U actual]); Int2 OTA 140×87 at (190,20) retained
original/untrimmed; decap/Cnb 120×67 at (340,20); switches 100×67
shifted +10 east to (190,108) to clear envelope top y112 (area
unchanged); Int1 cap 154×156 at (10,119); Int2 cap 100×90 at
(180,185); comparator 70×71 at (290,185). Shared trim ref+Rset
60×40 at (1015,210) retained gross (shared decoder removed, no
shrink credit taken). Routing overlays as 026 (south trunk in
exclusion [U legality], nb trunks, pb_trim_p trunk y112..115).
Placed ×3 = 242,514, overlap 0, containment 0 — geometry-clean only.
×6 sensitivity adds trim2 envelope 32×92 at (465,20)/channel:
placed 251,346, overlap/containment 0, but **Int2 nd route 135 µm
FAILs ≤20 µm adjacency** (retained from 026; Int2 chop/injection
point also [U], ota_static defined-not-instantiated).

Limiting dimensions retained: OTA box 140×87 = **12,180** vs core125
demand **15,668.25**, **overflow 3,488.25 µm²/OTA unplaced**; Int1
stack 20+87+12+156 = **275, slack 0 µm** — core125 growth needs
+24.9 µm height at w140 (or +40.1 µm width at h87). Envelope growth
does not absorb OTA growth; both are unplaced/overflow at 275.

## 5. Ledger: 026 reproduced, line bridge to revised (no double-count)

026 reproduced exactly: ×3 total 447,539, usable **−26,789**, reserve
**−39,164**; ×6 total 464,732, usable −43,982, reserve −56,357.
Bridge (checker-asserted, lines sum to revised total):

| Line | ×3 µm² | ×6 µm² |
|---|---:|---:|
| Mission026 total | 447,539 | 464,732 |
| − booked per-OTA routed trim+register (n×1,444.91) | −4,334.72 | −8,669.44 |
| + revised envelope gross (n×2,944) | +8,832 | +17,664 |
| − shared decoder routed (600×1.25) | −750 | −750 |
| diode shortfall 28.8/bank | **0 — not added** | **0 — not added** |
| **Revised total** | **451,286** | **472,976** |
| Usable margin (420,750) | **−30,536 FAIL** | **−52,226 FAIL** |
| Reserve-90% margin (408,375) | **−42,911 FAIL** | **−64,601 FAIL** |

The 28.8 is not a bridge line: diode gate 172.8 was already inside
booked 324.90×3.25; the envelope diode rect (484) covers gate + cell
pitch + dummies. Adding 28.8×n would double-count. Shared ref+Rset
routed 629.28 retained (Rset 200 still [U]: no resistor in netlist).
Congestion (placed + unplaced, bridge diff −227 as 026): ×3 451,059,
margin −30,309 FAIL; ×6 margin −51,999 FAIL. Excluded, unpriced:
Candidate B, Cnb delta (§6), NVM/OTP retention, level-shift [U].

## 6. Bandgap/routing trace + break-evens; Cnb

Bandgap **75,000** [U] (verified ref cells subsumed 19,548, unproven
remainder 55,452; nb_trim_i generator/Cnb/bias sharing hide inside
it). Routing **79,377** = 25% of subtotal 317,509 [E]; 1 point =
3,175. Revised ×3 deficit 30,536: bandgap break-even ≤**50,571**
(routing linked) / ≤44,464 (fixed); routing break-even ≤**48,841**
= 15.4% of subtotal. Reserve deficit 42,911: bandgap ≤40,671 linked;
routing ≤36,466 (11.5%). ×6: bandgap ≤33,219 linked; routing
≤27,151 (8.6%). Priority unchanged: bandgap drawn-cell repricing
first, routing/guard drawn evidence second, decoder/Cnb freeze third
(cheap decisions), keepout renegotiation owner-gated last.

Cnb: decks carry **Cnb nb_cascn 10 pF** (single-OTA fixture) vs
**2 pF** ledger [U]; Δ8 pF × (OTAs sharing Cnb [U]) × cap density
[U] — unpriced, not in bridge. Decap zone 120×67 = 8,040/ch is the
only candidate host (break-even density 0.995 fF/µm² if per-OTA).
Freeze count+value+density before any fit claim.

## 7. Smallest dimension-change proposal [P, owner-gated, not booked]

Height is the smaller change (width parity ×3: 1,770 usable / 1,967
reserve). ×3: parity H 293.51 usable / 323.90 reserve; OTA stack
needs H ≥ 300. **Smallest H satisfying usable+stack: 275 → 300
(+25 µm)**; satisfying **reserve+stack: 275 → 324 (+49 µm)**.
×6 sensitivity: 307 (+32) usable+stack, 339 (+64) reserve+stack.
At 1650×275 as-is: **FAIL, no fit claim.** Any keepout change is an
owner decision; it also does not by itself place core125 growth,
prove the envelope drawn, or price Cnb/decoder/bandgap.

## 8. Residual statement

Envelope rules PASS under stated [P] pitch / [E] decoder allowances;
original 026 tiling REJECTED; 6/6 mutations REJECTED. Area FAIL ×3
(−30,536 usable / −42,911 reserve) and ×6 (−52,226 / −64,601);
core125 OTA overflow 3,488.25/OTA unplaced, stack slack 0; ×6 pin
access FAIL. DRC/LVS/PEX NOT_RUN; production/freeze/POR42/foundry
gates unchanged. Next: freeze decoder cell + Cnb, reprice bandgap
drawn cell, owner keepout decision (H300/H324) — in that order.
