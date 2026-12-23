# Mission026 part3 — layout/area (offline, 0 sims, no push/zip)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Sources: `mission025/layout/*`, `mission025/circuit/candidate_A_trim_dac.spice`,
`candidate_A_design.md`, `integration_wrapper_patch.spice`,
`candidate_B_sign_resolution.md`, `candidates025.json`.
**No fit claim. Both cases FAIL usable and reserve-90%.
DRC/LVS/PEX: NOT_RUN (separate).** Checker: `python3 check_layout.py`
(stdlib) → `checker_output.txt`, `checker_summary.json`, `before_after.svg`.
Inputs: `ledger_inputs.json`, `placement_geometry.json`.

## 1. Ledger [M arithmetic on E allowances]

A(n) = [n·(324.90·3.25 + 100) + 93.36·3.25 + 200 + 600] · 1.25;
Total(n) = 428,967 + 4,286n + A(n). Frame 1650×275: usable 420,750
(20 µm exclusion, reason [U]), reserve-90% 408,375.

| Case | A(n) | core125 | Total | Usable margin | Reserve margin | Parity H |
|---|---:|---:|---:|---:|---:|---:|
| ×3 Int1 only | 5,714 | 12,858 | **447,539** | **−26,789** | **−39,164** | 291.24 µm |
| ×6 Int1+Int2 | 10,049 | 25,716 | **464,732** | **−43,982** | **−56,357** | 301.66 µm |

Verified exactly as tasked (checker asserts). Bridge vs mission025:
A(3) 5,714 vs mission025 nominal 5,602 (+112: shared gate 57.6→93.36
adds +145, per-OTA gate 327.6→324.90 saves −33). Total ×3 447,539 vs
mission025 Acorr+Bcorr+core125×3 449,489: difference −1,950 = −Bcorr
2,063 +112 — **candidate B is not in Total(n)**; neither is any Cnb
delta or NVM/OTP retention (below). Headline 428,967 already FAILs
usable by −8,217 before trim/core125.

Term trace: 324.90 = netlist gate/OTA exactly (units 111.6 + 93
steering switches 27.9 + diode inputs L/R/D 172.8 + outputs 10.8 +
clamps 1.8) [M]; 93.36 = shared ref gate exactly (Xref_p 57.6 +
Xref_sink 34.76 + Xref_off 1.0) [M]; 3.25 layout factor and 1.25
routing/guard are [E] conventions; 100 register, 200 Rset, 600 decoder
are allowances audited in §3 — A(n) is a **conditional lower bound**,
not a drawn-cell area.

## 2. 4,286 core125 increment — validated, with a base mismatch [U]

Source devices (mission024 deck trace): mnf/mnc/mpref/mpout/mpc scaled
w,l ×√1.25 (area ×1.25). Scaled core gate Σw·l·m = 5,272.47; delta vs
unscaled = 5,272.47·(1−1/1.25) = **1,054.49**, booked 1,055;
×3.25×1.25 = 4,283.88 exact vs **4,286 booked (+2.12/OTA,
conservative)**. Split: layout 3,428.75 + routing 857.19 per OTA.
Arithmetic validated. **Base mismatch retained:** headline OTA row is
gate 3,766/OTA, but the ota_chop deck gate is ≈5,935 scaled / ≈4,881
unscaled — adding the delta to the headline assumes the headline OTA
is the unscaled version of the same core, which no file establishes
[U]. If the headline OTA is a different (smaller) OTA, core125
efficacy evidence and this delta do not transfer as booked.

Int1/Int2 count trace: Int1 = chopped OTA ×3 (chopper Δ×3 in
headline; core125/trim evidence is on ota_chop, nd1c/nd2c downstream
of bridge demodulator). Int2 = OTA ×3, chopping status [U];
`ota_static` is defined, not instantiated, so Int2 internal count and
an nd1c/nd2c-equivalent injection point are [U]. n=3 therefore books
Int2 original+untrimmed (efficacy fork retained); n=6 books Int2
core125+trim on an unproven injection point. Neither count is
evidence-matched for Int2.

## 3. Sharing / Cnb / Rset / decoder / code retention audit

| Item | Booked | Netlist/file fact | Disposition |
|---|---|---|---|
| Trim ref + pb_trim_p trunk | shared ×1 (93.36 gate) | `trim_ref_shared` ×1/AFE, analogue trunk to all DACs [M/P] | sharing valid; trunk routing in 1.25 factor [E] |
| Rset 200 | shared ×1 | **No resistor in netlist**; Xref_sink gated by external nb_trim_i from bandgap generator | placeholder or double-count vs bias/bandgap rows [U]; removing it: A −250, totals 447,289 / 464,482, still FAIL |
| Decoder 600 | shared ×1 | external digital; outputs selL/R/D×31 + clamp×3 = 96 lines/OTA | conditional: shared logic needs 93 latched drivers/OTA or 93 routed lines/OTA; local decode needs only 6 code lines/OTA but area moves per-OTA |
| Register 100/OTA | ×n | code = sign+5 mag + valid + parity (8 b/OTA) | plausible only as code latch; **not** 93 sel latches, level shift to 3.6 V [U], or retention |
| Code retention | 0 | NVM/flash loaded at boot preferred, OTP fallback [P] | on-chip OTP/NVM area unbooked [U]; off-chip retention = system cost, not AFE area |
| Cnb | 0 delta | deck 10 pF on single-OTA nb_cascn vs ledger 2 pF [U]; nb shared-trunk vs per-OTA [U] | unpriced: Δarea = 8 pF × (OTA count sharing Cnb) × cap density [U]; freeze count+value before any B′/guard layout; decap zone 120×67/ch is the only candidate host |
| nb_trim_i generator | 0 | external shared bandgap current | assumed inside bandgap/bias rows [U] — same rows priced in §6 |

Local-decoder alternative [E, mission025 high-case basis 950/OTA
decoder+register]: A(3) = 8,152 (+2,438 vs booked), A(6) = 15,674
(+5,625). Decoder architecture freeze is therefore a ±2.4k/5.6k area
decision hiding inside a 600 allowance — resolve before layout, not
after.

## 4. 30×88 zone reconcile + dimensioned geometry [P]

Old zone 30×88 = 2,640/OTA gross vs A amortised 1,905/OTA (×3) /
1,675/OTA (×6), per-OTA routed demand 1,445, shared routed demand
1,379 (ref+Rset+decoder). The zone was never the ledger charge; it
over-reserved 735–965/OTA gross while leaving register/shared blocks
unplaced. `placement_geometry.json` now dimensions, per channel
(offsets 0/550/1100, usable y20..275): Int1 OTA core125 zone 140×87
at (10,20) with growth unplaced (§5), **trim bank 24×72 at (156,24)**
tiling exactly: tap/guard strips 2×72 ×2, unit array 31+dummies
12×56, steering switches 93 in 6×56, sel trunk channel 2×72, diode
buses L/R/D (m16×3) 18×8, mirror outputs+clamps 18×8; register/
decoder interface 24×8 at (156,96); Int2 OTA 140×87, decap/Cnb
120×67, switches 100×67, Int1 cap 154×156, Int2 cap 100×90,
comparator 70×71 (mission025 v2 retained); shared ref/Rset/decoder
60×40 at (1015,210) in ch1 east strip (gross 2,400 vs routed demand
1,379); routing overlays: south trunk 1650×20 in exclusion [U if
allowed], nb trunks 4×255 at x548/1098, pb_trim_p trunk 1380×3 at
y112..115 with spurs to banks. nd1c/nd2c pins [P locations, U actual]:
OTA east edge (150,78)/(150,42) per channel, trim outputs (156,78)/
(156,42) — matched 6 µm routes, diff 0, inside ≤20 µm adjacency and
±2 µm matching rules. ×6 adds trim2 bank+register in each east strip
(465,24)/(465,96).

Checker results: before placed 239,202 overlap 0 containment 0;
**after ×3 placed 239,442, overlap 0, containment 0, spare 181,308 —
PASS-geometry-only**; after ×6 placed 245,202, overlap 0,
containment 0, but **pin-access FAIL**: Int2 nd route 135 µm ≫ 20 µm
adjacency (crosses decap/switches); the alternative (trim2 beside
Int2 OTA) displaces decap 8,040/ch to unplaced. Sel-trunk check:
93 lines in a 2 µm channel at assumed 0.4 µm pitch [P/U] = 5/layer,
19 layers — shared-decoder routing as drawn is not credible; local
decoder (6 code lines/OTA) or a wider digital channel is required.
Congestion (placed gross + unplaced demand, bridge diff −227 =
placed zones vs headline rows, as mission025): ×3 total 447,312,
margin **−26,562 FAIL**; ×6 total 464,505, margin **−43,755 FAIL**.
Unplaced demand ×3 ≈ 207,870 incl. bandgap 75,000 + routing 79,377 +
core125 growth/routing + A remainder. Before/after: `before_after.svg`.

## 5. One geometry-derived improvement + limiting dimension

Improvement [P/E]: trim bank+register gross 1,920/OTA vs 30×88 zone
2,640 → **720/OTA gross-zone recovery, ×3 2,160, ×6 4,320**, with
guard/taps/trunk explicitly inside the 24×72 tiling and nd routes
shortened to a matched 6 µm. Honest scope: ledger A(n) already
charges less than the old zone, so **Total(n) is unchanged**; the
recovery is congestion headroom that only pays if freed gross hosts
unplaced demand (it covers 720 of the 3,488/OTA core125 overflow).
Bank demand check: analog layout 1,056 + register 100 = 1,156 vs
gross 1,920 (66% overhead for guard/taps/trunk/routing) [E, undrawn].

Limiting dimension (proof): Int1 stack exclusion 20 + OTA 87 + gap
12 + cap 156 = **275 = frame height, slack 0 µm**. Core125 layout
growth 3,429/OTA cannot be absorbed in the OTA zone (12,180 gross vs
12,240 booked, already full; core125 demand 15,668, **overflow
3,488/OTA unplaced**): at fixed width 140 it needs +24.5 µm height
(stack 299.5), at fixed height 87 it needs +39.4 µm width (eats the
24 µm trim bank + 15.4 µm of Int2 OTA). Any guard ring, tap row or
pin-access channel growth in the stack likewise breaks containment.
Height is the binding dimension; width recovery (§5 improvement) is
the only local slack, and it is 5× too small for core125 growth.

## 6. Bandgap 75,000 / routing 79,377 — prioritised pricing [E]

| Lever | ×3 usable deficit 26,789 | ×6 usable deficit 43,982 |
|---|---|---|
| Bandgap break-even (routing linked 25%) | ≤53,569 (−28.6%) | ≤39,814 (−46.9%) |
| Bandgap break-even (routing fixed) | ≤48,211 | ≤31,018 |
| Routing break-even | ≤52,588 = 16.6% of subtotal | ≤35,395 = 11.1% |
| Deficit as fraction | 35.7% of bandgap, 33.7% of routing | 58.6% / 55.4% |

Reserve-90% break-evens ×3: bandgap ≤43,669 linked; routing ≤40,213
(12.7%). Routing = 25% of subtotal 317,509; 1 point = 3,175.
Priority order (evidence per area at risk):
1. **Bandgap drawn-cell repricing** — 75,000 [U], verified ref cells
   subsumed only 19,548, remainder 55,452 unproven; largest single
   uncertainty, and nb_trim_i/Cnb/bias sharing hides inside it.
2. **Routing/guard drawn evidence** — 79,377 [E]; overlap credit vs
   the 3.25 OTA multiplier and vs A/core125 1.25 factors is [U],
   none booked; exclusion-strip trunk legality [U] is part of it.
3. Decoder architecture freeze (+2,438/+5,625 risk, §3) and Cnb
   freeze (unpriced, §3) — cheap decisions, do before layout.
4. Cap-dummy sharing / decap sharing [E unproven, mission025] and
   owner keepout renegotiation (+5 µm H = +8,250 usable; parity
   291.24/301.66 µm) — owner-gated, not booked.

## 7. Residual statement

×3 usable deficit **26,789**, reserve **39,164**; ×6 **43,982 /
56,357**. Geometry ×3 is containment/overlap-clean with matched nd
access; ×6 fails pin access as placed; core125 growth is unplaced in
both. No recovery is booked. **No fit claim.** DRC/LVS/PEX NOT_RUN;
production, freeze, POR42, foundry gates unchanged.
