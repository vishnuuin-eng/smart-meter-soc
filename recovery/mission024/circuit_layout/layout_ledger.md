# Layout placement + AFE area ledger before/after (offline, 0 sims)

Labels [M]/[E]/[P]/[U]. No drawn layout exists for A/B; dimensions are
placement intent [P] with area arithmetic [E] on [M] ledger rows.
**No fit claim.**

## L1. Baseline ledger [M autonomy013/014/016]

Headline nominal 428.967k µm² = subtotal 317.509k (bandgap 75.0 [U],
bias 11.0, decap 24.0, Int1 cap×3 72.072 [M drawn 154×156 µm/ch],
Int2 cap×3 27.0, OTA×6 73.437 [E gate 3,766 µm² ea ×3.25],
comparator×3 15.0 [U], switches×3 20.0) + routing/guard 25% 79.377k
+ PGA×1 16.0k + chopper delta×3 14.316k + clamp×3 0.244k + PGA WL×2 1.521k.
Option C frame 1650×275 µm: gross 453.750k, usable 420.750k,
reserve-90% 408.375k. **Usable margin −8.217k FAIL, reserve −20.592k FAIL.**
Parity usable height 280.0 µm. Core125 is NOT in headline; it is a
scenario delta +1,055 µm² gate/OTA ⇒ ×3 layout+routing +12.858k,
×6 +25.716k [M autonomy016].

## L2. Preferred dimensioned placement [P]

Frame 1650 (x) × 275 (y) µm, three channel columns 550 µm wide
(ch0 x0–550, ch1 550–1100, ch2 1100–1650), PGA×1 in ch1 column [U which
channel — ledger books one PGA total]. Per column, north→south:

| Zone | Dimensions µm [P] | Area k µm² | Placement rule |
|---|---|---:|---|
| Int1 cap array | 154×156 [M drawn] | 24.024 | north edge, x offset +10 in column; dummy ring shared with neighbour column if O2 adopted (L3) |
| Int2 cap array | 100×90 | 9.000 | east of Int1 cap, same north band |
| Comparator | 70×71 | 4.970 | north-east corner of column |
| Switches/level shift | 100×67 | 6.700 | mid-east, adjacent cap bottom plates |
| Int1 OTA (chopped) | 140×87 | 12.180 | south of Int1 cap, nd1c/nd2c pins on east edge |
| **Trim DAC A (per Int1 OTA)** | **30×88 strip** | **2.640 gross zone, 0.55 booked [E]** | **immediately east of Int1 OTA, mirror-output drains ≤20 µm from nd1c/nd2c pins, common-centroid unit array, dummy units at both ends** |
| Int2 OTA | 140×87 | 12.180 | south of Int2 cap; trim strip only if Int2 chopped [U] |
| Local decap + Cnb split | 120×67 | 8.040 | south-east; Cnb split 1.67 pF/OTA if 10 pF total [U vs 2 pF ledger] |
| Shared strip (bandgap/bias) | 1650×45 across south edge | 74.250 zone | bandgap centre (x575–1075), bias+trim reference+B CTAT generator flanking centre, nb trunk routed north along column boundaries x=550/1100 with decap at each OTA |

Adjacency rules [P]: trim unit array common-centroid with gradient axis
perpendicular to OTA input-pair axis; nd1c/nd2c trim routes equal length
±2 µm, shielded by vss, no chop-clock crossing; nb trunk no parallel run
>50 µm with chbr clocks; guard replica (B) inside OTA zone south edge,
Rguard in shared strip if poly area allows [U]. Zone areas sum exceeds
usable by the L3 deficit — placement does not magically fit; overflow is
the routing/guard allowance, which is exactly the unproven row.

## L3. Before/after ledger [E arithmetic on M rows]

A cost [E]: per-OTA layout 0.55k µm² (gate ≈0.20k: 31 units 112 µm² +
steering/mirrors/decoder share; layout factor ≈2.75, inside OTA×3.25
multiplier convention) ⇒ ×3 = 1.650k, ×6 = 3.300k.
B cost [E]: shared CTAT gen+sink 0.15k + guard/Rguard 0.08k/OTA
⇒ ×3 basis 0.390k, ×6 basis 0.630k; rounded B shared booking 0.40k (×3 case).

| Case | Total k µm² | Option C usable margin | Reserve-90% margin | Verdict |
|---|---:|---:|---:|---|
| Headline before [M] | 428.967 | **−8.217** | −20.592 | FAIL |
| + A×3 + B (no recovery credit) | 431.017 | **−10.267** | −22.642 | FAIL, residual deficit 10.267k |
| + A×6 + B (Int2 also trimmed) | 432.867 | **−11.917** | −24.292 | FAIL |
| + A×3 + B + O2 cap-dummy sharing low end −12.7k [E unproven] | 418.317 | +2.433 | −9.942 | usable arithmetic only, reserve FAIL, **no fit claim** |
| Core125 ×3 path instead of A+B [M scenario] | 441.825 | −21.075 | −33.450 | FAIL worse |
| Core125 ×6 path [M scenario] | 454.683 | −33.933 | −46.308 | FAIL worse |

Recovery items ranked by evidence, none booked except O2 sensitivity:
O2 cap-dummy sharing 12.7–25.4k [E autonomy013, highest matching risk —
needs extracted A/B]; O5 guard discipline 8–30k [U latch-up rules];
bandgap 75k [U] drawn-cell repricing (verified ref cells 19.548k subsumed
— largest single uncertainty, could close deficit alone or not at all);
routing 25% vs OTA multiplier overlap credit [U, no credit booked];
decap sharing/MOS-cap in OTA whitespace [P, unquantified].
A+B avoided cost vs core125: 10.808k (×3) / 21.816k (×6) [E] — comparison
only, headline never contained core125.

**Residual deficit statement:** with A×3+B and no unproven recovery,
Option C usable deficit is **10.267k µm²** (parity height 281.2 µm);
closing it needs O2/O5/bandgap evidence or owner keepout renegotiation
(C+290 usable +14.483k / reserve −0.367k after A×3+B [E]; C+300 reserve
+14.483k). Keepout remains owner-gated; DRT 259 violations iter4 and
unsigned RTL freeze unchanged [M].
