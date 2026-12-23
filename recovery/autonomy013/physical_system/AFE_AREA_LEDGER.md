# AUTONOMY-013 Task D — AFE area ledger, reconciled

**Verdict: AFE fit FAIL, no fit claim.** Nominal AFE 396.886 kµm² (0.3969 mm²)
vs keepout A 1650×200 µm = 330.0 kµm². Option C 1650×275 with 1 PGA had
usable margin +7.864 kµm² (+1.9%); booking the Mission016 chopper delta
×3 (+14.316 kµm² nominal) makes it **−6.452 kµm² usable / −18.827 kµm²
reserve-90% — FAIL**. Keepout renegotiation is an owner decision.
Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Arithmetic: `validate.py` → `results.json` (recomputed, not transcribed).
Sources: `smrecovery009/physical/report.md` (normalized ledger),
`smrecovery010/011/physical_fw/report.md` (alternatives/Option C pilot),
`mission016/mc_aeic_area/{README.md,area_ledger.json}` (chopper delta),
`mission016/{chopper,pga}/README.md` (clamp/PGA adders).

## 1. Components sum check (kµm², ×3 where per-channel)

| Block | Low | Nominal | High | Label |
|---|---:|---:|---:|---|
| Bandgap + reference (shared) | 75.0 | 75.0 | 75.0 | [U] point, no layout; verified ref cells 19.548k subsumed, not additive |
| Bias gen + replica/regulated incr. | 2.0 | 11.0 | 20.0 | [E]; REG repricing risk (gate alone 9.426k) |
| Decap supply+bias local | 18.0 | 24.0 | 30.0 | [E]; Cnb 2 pF inside, not deletable |
| Int1 cap array ×3 | 72.072 | 72.072 | 72.072 | [M] drawn 154×156 µm/ch, dummy ring inside |
| Int2 cap array ×3 | 18.0 | 27.0 | 36.0 | [E] PCell regen required |
| OTA ×6 (Int1+Int2 × 3 ch) | 56.490 | 73.437 | 90.384 | [E] gate 3,766 µm² ea [M] ×2.5/3.25/4.0 |
| Comparator ×3 | 10.0 | 15.0 | 20.0 | [U] no drawn cell (`comp_rc` is Miller RC, not comparator) |
| Switches + level shifters ×3 | 10.0 | 20.0 | 30.0 | [E] undesigned; drawn chop core 3.806k inside (012), 16.194k remainder [U] |
| **Subtotal (recomputed)** | **261.562** | **317.509** | **373.456** | sum checks exact in `validate.py` |
| Routing/guard/separation | 52.312 (20%) | 79.377 (25%) | 112.037 (30%) | [E]; overlap with OTA multiplier unproven, **no credit booked** |
| **Total** | **313.874** | **396.886** | **485.493** | old stated roll-up 310/360/420 is a compressed judgment range, not a sum — must not be a savings baseline (009) |

Uncertainty concentration: routing/guard 20.0% + bandgap [U] 18.9% +
OTA 18.5% + Int1 [M] 18.2% = 75.6% of nominal. Bandgap [U] alone (75k)
exceeds the whole nominal keepout gap (66.886k). Even 100% routing-overlap
credit leaves subtotal 317.509k > usable A 297.0k — accounting cannot fit A.

## 2. Mission016 deltas

**Chopper (015 candidate, booked in 016):** gate delta/OTA 1,084.8 µm²
(mpc1/2 +960.0, mpref/mpout +120.0, branch switches +4.8; the 016 README
table prints "+60" for the mpref row — its own JSON rows sum 960+120+4.8
= 1,084.8, recomputed here). Layout ×3.25 nominal, +25% routing, incl.
Rnb 21k→45k nominal (192 µm²/resistor [E]) + 300 ns sequencer 0.3k [E/U]:
**×3 (Int1/ch, primary) +14.316k; ×6 (if Int2 also chopped [U]) +28.257k.**
Multiplier sensitivity ×3: gate-only floor +4.068k (only surviving case,
multiplier <1.933 needed) / ×2.5 +10.170k ⇒ usable −2.306k FAIL.
1.6 V rail generator, Cnb 10 pF vs 2 pF row, per-OTA drivers: [U], unledgered.

**Not yet in the 14.316k (Mission016 recommended candidate):**
diode-stack clamp 4× w10/l0.5 = 20 µm² gate/OTA ⇒ ×3 layout ≈ +0.244k [E];
PGA input WL×2 delta +468 µm² (468→936) ⇒ +0.468k if footprint,
+1.521k if gate×3.25 [E, basis unstated in 016 PGA report].
Combined unledgered **+0.71…+1.77k** — every margin below worsens by that
much; it does not change any verdict sign except it deepens FAILs.
PGA fallback C (WL×2+fold WL×4, if fchop frozen) would add +5.682k class.

**PGA adder:** 16.0 kµm²/ch [E] MOS-Cl (routing inside estimate; +25% on
top double-counts ~4k/ch), 27.0k if MIM-Cl — cap technology is critical-path:
MIM-Cl alone made Option C usable −3.136k before the chopper delta.

## 3. Keepout options quantified (nominal, margins kµm², + = fits)

Totals: baseline+PGA1 412.886k · +chop×3 427.202k · +chop×6 441.143k ·
+chop×3+PGA3 459.202k. Full grid in `results.json:margins_k`.

| Frame | keep/usable/reserve90 | baseline+PGA1 usable/reserve | chop×3+PGA1 usable/reserve | chop×6+PGA1 usable/reserve |
|---|---|---|---|---|
| A 1650×200 | 330.0/297.0/297.0 | −115.886/−115.886 FAIL | −130.202 FAIL | −144.143 FAIL |
| B 1650×250 | 412.5/379.5/371.25 | −33.386/−41.636 FAIL (keepout −0.386) | −47.702 FAIL | −61.643 FAIL |
| C 1650×275 | 453.75/420.75/408.375 | **+7.864/−4.511** | **−6.452/−18.827 FAIL** (keepout +26.548) | −20.393/−32.768 FAIL |
| C+ 1650×290 [P] | 478.5/445.5/430.65 | +32.614/+17.764 | +18.298/+3.448 | +4.357/−10.493 |
| C+ 1650×300 [P] | 495.0/462.0/445.5 | +49.114/+32.614 | +34.798/+18.298 | +20.857/+4.357 |

Parity gross heights at 1650 µm width (chop×3+PGA1): keepout 258.9 µm,
usable 278.9 µm, reserve-90% 287.7 µm (×6: 267.4/287.4/297.1; PGA3+chop×3
usable 298.3/reserve 309.2). So **290 µm is the first round height with
usable+reserve fit at nominal ×3** — arithmetic only: it steals 90 µm from
logic/SRAM-row space, moves the DRT keepout-edge band (89/259 violations at
y≈580) north unrouted [U], and still rests on 100k+ of undrawn geometry
(bandgap/comparator/switches) plus allowance routing. **Not a fit claim.**
Low scenario fits A-keepout only; high scenario (485.5k) fits nothing ≤300 µm
usable with PGA. Two-region D2 (all shared moved south→core, 010): south
usable margin +21.6k before chop ⇒ +7.284k after chop×3, but secondary
137.5k consumes core area and inter-region routing penalty [U] +8…20k
sensitivity erases it; decap locality and reference distribution degrade.
D1 (bandgap+decap) mirrors C: −6.452k after chop×3 FAIL.

Reduction stacks (009, unbooked): conservative 22–31k / moderate 35–48k /
aggressive 60–95k (rests on unrecorded 350 Ω/sq baseline + matching/
latch-up risk) vs nominal A-gap 66.886k — none credibly closes A; against
Option C chop×3 usable gap 6.452k, cap-dummy sharing (O2, 12.7–25.4k [E],
highest matching risk) or guard discipline (O5, 8–30k [E], latch-up rules
[U]) could arithmetically close it, but only with extracted A/B evidence.
AZ/CDS (+9–15k) or ping-pong (+30–50k) flicker adders reopen any closure.

## 4. Owner decision required (separated in NEXT_TASK_MANIFEST.md)

Choose: (i) C+ height ~290–300 µm, (ii) D2 two-region, (iii) fund O2/O5
extracted-evidence path at C 275, or (iv) accept AFE FAIL / re-scope
(PGA count, Int2 chopping ×3 vs ×6 confirmation is architecture input).
No option is die-size-neutral on current evidence: DRT is not converged
(259 iter4) at current occupancy, freeze unsigned.
