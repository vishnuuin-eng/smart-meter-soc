# Mission038 floorplan decision — F2 pick, F1 fallback

Date: 2026-12-24. Owner (Vishnuu): "Both are good depending upon the
requirements you can choose" — decision delegated to Muse.

## Decision
- **Pick: F2_target20** — 154x82 um, 12,628 um2, empty 19.0%.
  Rationale: PPA (area) is the standing priority; F2 is -35% vs D3 base
  (19,541 um2) and -5.7% vs F1 (13,398 um2), meets the owner's <=20%
  empty-area target, keeps exact mirror symmetry and INP ABBA.
- **Fallback: F1_strict3um** — 154x87 um, 13,398 um2, empty 23.6%,
  3 um clear between every row.

## Condition / falsifier
F2 reaches 19.0% only with 2 um vertical device spacing and 3 um routing
channels routed OVER the arrays in upper metal. This is conditional on
detailed layout + PEX proving nd1c/nd2c shielding/coupling acceptable
(nd parasitic budget <=~100 fF/node from Mission034; PEX was 56 fF/node).
**If PEX nd shielding/coupling fails, fall back to F1** — do not weaken
the nd budget to keep F2.

## Unchanged limits
- Floorplan only: no DRC/LVS/sim yet; h12 row height is an allowance,
  not measured (034 GDS pitch was 24 um uncompacted).
- Schematic precision gates before detailed layout (ss tail triode
  -174 mV at CM=1.65 V from Mission037 still open).
- Production HOLD; milestone not closed.
