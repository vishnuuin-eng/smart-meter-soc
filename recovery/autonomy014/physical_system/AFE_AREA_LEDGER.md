# AUTONOMY014 AFE area ledger update (from autonomy013)
**Verdict: fit FAIL, no fit claim.** Labels [M]/[E]/[P]/[U]. Recompute: `python3 validate.py` -> results.json.
013 headline (nominal 396.886 + PGA1 16.0 + chop x3 14.316) = 427.202 k um2; Option C usable margin -6.452k.
**014 booking (013 queue A2):** diode-stack clamp x3 +0.244k [E] (20 um2 gate/OTA x3.25 x3 x1.25 routing)
and PGA input WLx2 +1.521k [E] on gate-area basis (468 um2 gate delta x3.25; footprint floor +0.468k
kept as sensitivity scenario). Basis resolved as gate area because 468 = W*L delta of input pair, not drawn footprint.
**New headline 428.967 k um2 (0.4290 mm2).**
| Frame | usable margin | reserve90 margin |
|---|---:|---:|
| A 1650x200 | -131.967k | -131.967k |
| C 1650x275 | **-8.217k FAIL** | **-20.592k FAIL** |
| C+ 1650x290 | +16.533k | +1.683k (thin) |
| C+ 1650x300 | +33.033k | +16.533k |
Parity height headline: usable 280.0 um, reserve90 288.9 um at 1650 width. C+290 reserve margin
+1.683k (0.4%) is inside estimate error (bandgap 75k [U], comparator 15k [U], OTA multiplier [E],
1.6V rail/drivers unledgered) — arithmetic only, NOT a fit claim. Chop x6 variant 442.908k and
PGA3 variant 460.967k in results.json. Keepout renegotiation remains owner decision; stealing
strip height costs logic/core area with DRT unconverged (259 iter4).
Unchanged rows/uncertainty: see autonomy013 AFE_AREA_LEDGER.md (subtotal 317.509k, routing 25% 79.377k).
